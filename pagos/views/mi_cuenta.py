from datetime import timedelta
from uuid import uuid4

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from cuentas import notificaciones as messages
from gestion.models import Jugador

from ..models import Mensualidad, PagoWebpay
from ..webpay import crear_transaccion_webpay, confirmar_transaccion_webpay


@login_required(login_url="cuentas:login")
def mis_pagos(request):
    perfil = getattr(request.user, "perfil", None)
    if not perfil or perfil.rol not in ("jugador", "apoderado"):
        return redirect("cuentas:sin_permiso")

    jugadores = Jugador.objects.none()
    if perfil.rol == "jugador" and perfil.jugador_id:
        jugadores = Jugador.objects.filter(pk=perfil.jugador_id)
    elif perfil.rol == "apoderado" and perfil.apoderado_id:
        jugadores = Jugador.objects.filter(apoderado_id=perfil.apoderado_id)

    mensualidades = (
        Mensualidad.objects
        .filter(jugador__in=jugadores)
        .select_related("jugador", "jugador__categoria")
        .order_by("-anio", "-mes", "jugador__nombre_completo")
    )
    hoy = timezone.localdate()
    estado_cuenta = mensualidades.aggregate(
        total_pagado=Sum("monto", filter=Q(esta_pagada=True)),
        saldo_pendiente=Sum("monto", filter=Q(esta_pagada=False, monto__gt=0)),
        saldo_vencido=Sum(
            "monto",
            filter=Q(
                esta_pagada=False,
                monto__gt=0,
                fecha_vencimiento__lt=hoy,
            ),
        ),
    )
    return render(
        request,
        "pagos/mis_pagos.html",
        {
            "mensualidades": mensualidades,
            "hoy": hoy,
            **estado_cuenta,
        },
    )


@login_required(login_url="cuentas:login")
@require_POST
def iniciar_pago_webpay(request, mensualidad_id):
    perfil = getattr(request.user, "perfil", None)
    if not perfil or perfil.rol not in ("jugador", "apoderado"):
        return redirect("cuentas:sin_permiso")

    if perfil.rol == "jugador" and perfil.jugador_id:
        jugadores = Jugador.objects.filter(pk=perfil.jugador_id)
    elif perfil.rol == "apoderado" and perfil.apoderado_id:
        jugadores = Jugador.objects.filter(apoderado_id=perfil.apoderado_id)
    else:
        jugadores = Jugador.objects.none()

    mensualidad = get_object_or_404(
        Mensualidad.objects.select_related("jugador", "jugador__categoria").filter(
            jugador__in=jugadores
        ),
        pk=mensualidad_id,
    )
    if mensualidad.esta_pagada or not mensualidad.monto or mensualidad.monto <= 0:
        messages.warning(request, "Esta cuota no está disponible para pago en línea.")
        return redirect("pagos:mis_pagos")

    intento_activo = PagoWebpay.objects.filter(
        mensualidad=mensualidad,
        usuario=request.user,
        estado=PagoWebpay.Estado.PENDIENTE,
    ).first()
    if intento_activo:
        vigente = intento_activo.fecha_creacion > timezone.now() - timedelta(minutes=5)
        mismo_monto = intento_activo.monto == mensualidad.monto
        if (
            vigente
            and mismo_monto
            and intento_activo.token
            and intento_activo.url_webpay
        ):
            return render(
                request,
                "pagos/continuar_webpay.html",
                {"intento": intento_activo},
            )
        intento_activo.estado = PagoWebpay.Estado.ERROR
        intento_activo.fecha_confirmacion = timezone.now()
        intento_activo.save(update_fields=["estado", "fecha_confirmacion"])

    orden_compra = f"AB{uuid4().hex[:24]}"
    intento = PagoWebpay.objects.create(
        mensualidad=mensualidad,
        usuario=request.user,
        orden_compra=orden_compra,
        sesion_id=f"AB-{request.user.pk}-{uuid4().hex[:20]}",
        monto=mensualidad.monto,
    )
    url_retorno = request.build_absolute_uri(
        reverse("pagos:retorno_webpay")
    )

    try:
        respuesta = crear_transaccion_webpay(
            intento.orden_compra,
            intento.sesion_id,
            int(intento.monto),
            url_retorno,
        )
        intento.token = respuesta["token"]
        intento.url_webpay = respuesta["url"]
        intento.save(update_fields=["token", "url_webpay"])
    except Exception:
        intento.estado = PagoWebpay.Estado.ERROR
        intento.fecha_confirmacion = timezone.now()
        intento.save(update_fields=["estado", "fecha_confirmacion"])
        messages.error(
            request,
            "No se pudo iniciar el pago. Inténtalo nuevamente más tarde.",
        )
        return redirect("pagos:mis_pagos")

    return render(
        request,
        "pagos/continuar_webpay.html",
        {"intento": intento},
    )


@csrf_exempt
@require_http_methods(["GET", "POST"])
def retorno_webpay(request):
    datos = request.POST if request.method == "POST" else request.GET
    token = datos.get("token_ws") or datos.get("TBK_TOKEN")
    orden = datos.get("TBK_ORDEN_COMPRA")

    intentos = PagoWebpay.objects.select_related(
        "mensualidad__jugador",
        "mensualidad__jugador__categoria",
    )
    intento = intentos.filter(token=token).first() if token else None
    if intento is None and orden:
        intento = intentos.filter(orden_compra=orden).first()

    if intento is None:
        return render(
            request,
            "pagos/resultado_webpay.html",
            {"mensaje": "No pudimos identificar el intento de pago.", "exitoso": False},
        )

    if datos.get("TBK_TOKEN") or not datos.get("token_ws"):
        if intento.estado == PagoWebpay.Estado.PENDIENTE:
            intento.estado = PagoWebpay.Estado.CANCELADO
            intento.fecha_confirmacion = timezone.now()
            intento.save(update_fields=["estado", "fecha_confirmacion"])
        mensaje = "El pago fue cancelado o interrumpido. La cuota sigue pendiente."
        return render(
            request,
            "pagos/resultado_webpay.html",
            {"intento": intento, "mensaje": mensaje, "exitoso": False},
        )

    if intento.estado == PagoWebpay.Estado.APROBADO:
        return render(
            request,
            "pagos/resultado_webpay.html",
            {
                "intento": intento,
                "mensaje": "El pago ya había sido confirmado.",
                "exitoso": True,
            },
        )
    if intento.estado != PagoWebpay.Estado.PENDIENTE:
        return render(
            request,
            "pagos/resultado_webpay.html",
            {
                "intento": intento,
                "mensaje": "Este intento ya tiene un resultado y no se volverá a procesar.",
                "exitoso": False,
            },
        )

    try:
        with transaction.atomic():
            intento = PagoWebpay.objects.select_for_update().select_related(
                "mensualidad"
            ).get(pk=intento.pk)
            if intento.estado != PagoWebpay.Estado.PENDIENTE:
                raise ValueError("El intento ya fue procesado.")

            mensualidad = Mensualidad.objects.select_for_update().get(
                pk=intento.mensualidad_id
            )
            respuesta = confirmar_transaccion_webpay(token)
            respuesta_valida = (
                respuesta.get("status") == "AUTHORIZED"
                and respuesta.get("response_code") == 0
                and respuesta.get("buy_order") == intento.orden_compra
                and respuesta.get("session_id") == intento.sesion_id
                and respuesta.get("amount") == int(intento.monto)
            )
            intento.fecha_confirmacion = timezone.now()
            monto_vigente = mensualidad.monto == intento.monto
            if respuesta_valida and monto_vigente:
                if not mensualidad.esta_pagada:
                    mensualidad.esta_pagada = True
                    mensualidad.fecha_pago = timezone.now()
                    mensualidad.medio_pago = "webpay"
                    mensualidad.save(
                        update_fields=["esta_pagada", "fecha_pago", "medio_pago"]
                    )
                intento.estado = PagoWebpay.Estado.APROBADO
                intento.codigo_autorizacion = respuesta.get(
                    "authorization_code", ""
                )
                mensaje = "Pago aprobado y mensualidad actualizada."
                exitoso = True
            elif respuesta_valida:
                intento.estado = PagoWebpay.Estado.REVISION
                mensaje = (
                    "Webpay autorizó el pago, pero el monto de la cuota cambió "
                    "durante la operación. Contacta a la administración del club."
                )
                exitoso = False
            else:
                intento.estado = PagoWebpay.Estado.RECHAZADO
                mensaje = "Webpay no aprobó el pago. La cuota sigue pendiente."
                exitoso = False
            intento.save(
                update_fields=[
                    "estado",
                    "codigo_autorizacion",
                    "fecha_confirmacion",
                ]
            )
    except Exception:
        intento.refresh_from_db()
        if intento.estado == PagoWebpay.Estado.PENDIENTE:
            intento.estado = PagoWebpay.Estado.REVISION
            intento.fecha_confirmacion = timezone.now()
            intento.save(update_fields=["estado", "fecha_confirmacion"])
            mensaje = (
                "No pudimos confirmar el resultado con Webpay. "
                "Consulta con tesorería antes de volver a pagar."
            )
            exitoso = False
        elif intento.estado == PagoWebpay.Estado.APROBADO:
            mensaje = "El pago ya había sido confirmado."
            exitoso = True
        else:
            mensaje = "Este intento ya se procesó y no cambió el estado de la cuota."
            exitoso = False

    return render(
        request,
        "pagos/resultado_webpay.html",
        {"intento": intento, "mensaje": mensaje, "exitoso": exitoso},
    )


@login_required(login_url="cuentas:login")
def comprobante_pago(request, mensualidad_id):
    perfil = getattr(request.user, "perfil", None)
    if not perfil or perfil.rol not in ("jugador", "apoderado"):
        return redirect("cuentas:sin_permiso")

    if perfil.rol == "jugador" and perfil.jugador_id:
        jugadores = Jugador.objects.filter(pk=perfil.jugador_id)
    elif perfil.rol == "apoderado" and perfil.apoderado_id:
        jugadores = Jugador.objects.filter(apoderado_id=perfil.apoderado_id)
    else:
        jugadores = Jugador.objects.none()

    mensualidad = get_object_or_404(
        Mensualidad.objects.select_related(
            "jugador",
            "jugador__categoria",
            "registrado_por",
        ).filter(jugador__in=jugadores),
        pk=mensualidad_id,
    )
    if not mensualidad.esta_pagada:
        messages.warning(request, "El comprobante estará disponible cuando se registre el pago.")
        return redirect("pagos:mis_pagos")

    return render(
        request,
        "pagos/comprobante_pago.html",
        {
            "mensualidad": mensualidad,
            "monto_formateado": f"{mensualidad.monto:,.0f}".replace(",", "."),
        },
    )