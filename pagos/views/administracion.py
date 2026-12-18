from smtplib import SMTPException

from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Min, Prefetch, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from cuentas import notificaciones as messages
from gestion.models import Categoria, Jugador

from ..forms import AsignarMensualidadForm, RegistrarPagoForm
from ..models import Mensualidad, PagoWebpay
from ..permisos import (
    usuario_puede_ver_pagos,
    usuario_puede_ver_resumen_financiero,
)
from ..webpay import devolver_transaccion_webpay


@login_required(login_url="cuentas:login")
def pagos(request):
    if not usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")
    
    ahora = timezone.localtime()
    hoy = timezone.localdate()
    mes_actual = ahora.month
    anio_actual = ahora.year
    
    jugadores = Jugador.objects.select_related('categoria').all()
    creadas = 0
    
    for jugador in jugadores:
        precio = jugador.categoria.precio_mensualidad if jugador.categoria else None
        if precio is not None and precio <= 0:
            precio = None

        mensualidad, created = Mensualidad.objects.get_or_create(
            jugador=jugador,
            mes=mes_actual,
            anio=anio_actual,
            defaults={'monto': precio}
        )
        if created:
            creadas += 1

    if creadas > 0:
        messages.info(request, f"El sistema generó automáticamente {creadas} cuotas para el mes {mes_actual}/{anio_actual}.")

    query = request.GET.get("q", "").strip()
    
    categoria_id = request.GET.get("categoria", "").strip() 
    
    mensualidades = Mensualidad.objects.select_related(
        "jugador",
        "jugador__apoderado",
        "jugador__perfil_usuario__usuario",
        "jugador__apoderado__perfil_usuario__usuario",
    ).prefetch_related(
        Prefetch(
            "intentos_webpay",
            queryset=PagoWebpay.objects.filter(
                estado=PagoWebpay.Estado.APROBADO
            ).order_by("-fecha_confirmacion"),
            to_attr="pagos_webpay_aprobados",
        )
    )
    
    if query:
        mensualidades = mensualidades.filter(
            Q(jugador__nombre_completo__icontains=query) | 
            Q(jugador__rut_jugador__icontains=query)
        )
        
    if categoria_id.isdigit():
        mensualidades = mensualidades.filter(jugador__categoria_id=categoria_id)
    else:
        categoria_id = ""

    pendientes = mensualidades.filter(esta_pagada=False).count()
    pagadas = mensualidades.filter(esta_pagada=True).count()
    mensualidades = list(mensualidades)
    for mensualidad in mensualidades:
        mensualidad.pago_webpay_aprobado = (
            mensualidad.pagos_webpay_aprobados[0]
            if mensualidad.pagos_webpay_aprobados
            else None
        )
        jugador = mensualidad.jugador
        correo = jugador.correo_contacto
        if jugador.apoderado:
            correo = jugador.apoderado.correo
            if not correo and hasattr(jugador.apoderado, "perfil_usuario"):
                correo = jugador.apoderado.perfil_usuario.usuario.email
        elif not correo and hasattr(jugador, "perfil_usuario"):
            correo = jugador.perfil_usuario.usuario.email
        mensualidad.tiene_correo_contacto = bool(correo)
    
    return render(request, "pagos/pagos.html", {
        "mensualidades": mensualidades,
        "pendientes": pendientes,
        "pagadas": pagadas,
        "query": query,
        "categorias": Categoria.objects.order_by("nombre_categoria"), 
        "categoria_id": categoria_id,
        "hoy": hoy,
    })


@login_required(login_url="cuentas:login")
def editar_mensualidad(request, mensualidad_id):
    if not usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    mensualidad = get_object_or_404(
        Mensualidad.objects.select_related("jugador"),
        pk=mensualidad_id,
    )
    if mensualidad.esta_pagada:
        messages.warning(request, "No se puede modificar una mensualidad que ya fue pagada.")
        return redirect("pagos:pagos")

    if request.method == "POST":
        form = AsignarMensualidadForm(request.POST, instance=mensualidad)
        if form.is_valid():
            form.save()
            messages.success(request, "La mensualidad quedó actualizada.")
            return redirect("pagos:pagos")
    else:
        form = AsignarMensualidadForm(instance=mensualidad)

    return render(
        request,
        "pagos/asignar_mensualidad.html",
        {"mensualidad": mensualidad, "form": form},
    )


@login_required(login_url="cuentas:login")
def registrar_pago(request, mensualidad_id):
    if not usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    mensualidad = get_object_or_404(Mensualidad, pk=mensualidad_id)
    if mensualidad.esta_pagada:
        messages.warning(request, "Esta mensualidad ya fue pagada.")
        return redirect("pagos:pagos")
    if not mensualidad.monto or not mensualidad.fecha_vencimiento:
        messages.warning(request, "Configura el monto y la fecha límite antes de registrar el pago.")
        return redirect("pagos:pagos")

    if request.method == "POST":
        form = RegistrarPagoForm(request.POST)
        if form.is_valid():
            mensualidad.esta_pagada = True
            mensualidad.fecha_pago = timezone.now()
            mensualidad.medio_pago = form.cleaned_data["medio_pago"]
            mensualidad.monto = form.cleaned_data["monto"]
            mensualidad.registrado_por = request.user
            mensualidad.save()

            messages.success(
                request,
                f"Pago registrado para {mensualidad.jugador.nombre_completo}.",
            )
            return redirect("pagos:pagos")
    else:
        form = RegistrarPagoForm(
            initial={"monto": mensualidad.monto}
        )

    return render(
        request,
        "pagos/registrar_pago.html",
        {"mensualidad": mensualidad, "form": form},
    )


@login_required(login_url="cuentas:login")
def historial_pagos_jugador(request, jugador_id):
    if not usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    jugador = get_object_or_404(Jugador.objects.select_related('categoria'), pk=jugador_id)
    mensualidades = Mensualidad.objects.filter(jugador=jugador).order_by("-anio", "-mes")
    historial_webpay = PagoWebpay.objects.filter(
        mensualidad__jugador=jugador
    ).select_related("usuario", "devuelto_por", "mensualidad").order_by(
        "-fecha_creacion"
    )
    
    total_pagado = sum(m.monto for m in mensualidades if m.esta_pagada and m.monto)
    total_pendiente = sum(m.monto for m in mensualidades if not m.esta_pagada and m.monto)

    return render(request, "pagos/historial_jugador.html", {
        "jugador": jugador,
        "mensualidades": mensualidades,
        "historial_webpay": historial_webpay,
        "total_pagado": total_pagado,
        "total_pendiente": total_pendiente,
    })


@login_required(login_url="cuentas:login")
@require_http_methods(["GET", "POST"])
def devolver_pago_webpay(request, mensualidad_id):
    if not usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    mensualidad = get_object_or_404(
        Mensualidad.objects.select_related("jugador"),
        pk=mensualidad_id,
    )
    if not mensualidad.esta_pagada or mensualidad.medio_pago != "webpay":
        messages.warning(request, "Esta cuota no tiene un pago Webpay vigente para devolver.")
        return redirect("pagos:pagos")

    pago = PagoWebpay.objects.filter(
        mensualidad=mensualidad,
        estado=PagoWebpay.Estado.APROBADO,
    ).order_by("-fecha_confirmacion").first()
    if not pago or not pago.token:
        messages.error(request, "No se encontró un pago Webpay aprobado para esta cuota.")
        return redirect("pagos:pagos")

    if request.method == "GET":
        return render(
            request,
            "pagos/devolver_webpay.html",
            {"mensualidad": mensualidad, "pago": pago},
        )

    with transaction.atomic():
        mensualidad = Mensualidad.objects.select_for_update().get(
            pk=mensualidad_id
        )
        pago = (
            PagoWebpay.objects.select_for_update()
            .filter(
                mensualidad=mensualidad,
                estado=PagoWebpay.Estado.APROBADO,
            )
            .order_by("-fecha_confirmacion")
            .first()
        )
        if (
            not mensualidad.esta_pagada
            or mensualidad.medio_pago != "webpay"
            or not pago
            or not pago.token
        ):
            messages.warning(request, "El pago ya no está disponible para devolución.")
            return redirect("pagos:pagos")
        if mensualidad.monto != pago.monto:
            messages.error(
                request,
                "El monto de la cuota no coincide con el pago Webpay. Contacta a soporte antes de continuar.",
            )
            return redirect("pagos:pagos")

        pago.estado = PagoWebpay.Estado.DEVOLUCION_REVISION
        pago.save(update_fields=["estado"])

    try:
        respuesta = devolver_transaccion_webpay(pago.token, int(pago.monto))
    except Exception:
        messages.error(
            request,
            "Transbank no confirmó la devolución. El pago quedó en revisión; consulta su estado antes de intentarlo de nuevo.",
        )
        return redirect("pagos:pagos")

    tipo = respuesta.get("type", "")
    respuesta_exitosa = (
        tipo == "REVERSED"
        or (tipo == "NULLIFIED" and respuesta.get("response_code") == 0)
    )
    if not respuesta_exitosa:
        if tipo in ("NULLIFIED", "REVERSED"):
            pago.estado = PagoWebpay.Estado.APROBADO
            pago.save(update_fields=["estado"])
            messages.error(
                request,
                "Transbank rechazó la devolución. El pago se mantiene registrado.",
            )
        else:
            messages.error(
                request,
                "Transbank devolvió un resultado que requiere revisión. El pago no se modificó en el sistema.",
            )
        return redirect("pagos:pagos")

    pago.estado = PagoWebpay.Estado.DEVUELTO
    pago.fecha_devolucion = timezone.now()
    pago.tipo_devolucion = tipo
    pago.devuelto_por = request.user
    pago.save(
        update_fields=[
            "estado",
            "fecha_devolucion",
            "tipo_devolucion",
            "devuelto_por",
        ]
    )

    mensualidad.esta_pagada = False
    mensualidad.fecha_pago = None
    mensualidad.medio_pago = None
    mensualidad.registrado_por = None
    mensualidad.save(
        update_fields=[
            "esta_pagada",
            "fecha_pago",
            "medio_pago",
            "registrado_por",
        ]
    )
    messages.success(
        request,
        f"La devolución Webpay de {mensualidad.jugador.nombre_completo} fue confirmada.",
    )
    return redirect("pagos:pagos")


@login_required(login_url="cuentas:login")
def deudores(request):
    if not usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    categoria_id = request.GET.get("categoria", "")
    hoy = timezone.localdate()

    deudas = Mensualidad.objects.filter(
        esta_pagada=False,
        monto__gt=0,
        fecha_vencimiento__lt=hoy,
    ).values(
        "jugador__id",
        "jugador__nombre_completo",
        "jugador__rut_jugador",
        "jugador__categoria__nombre_categoria",
        "jugador__categoria__id",
    ).annotate(
        total_deuda=Sum("monto"),
        meses_vencidos=Count("id"),
        vencimiento_mas_antiguo=Min("fecha_vencimiento"),
    ).order_by("-total_deuda")

    if categoria_id.isdigit():
        deudas = deudas.filter(jugador__categoria__id=categoria_id)
    else:
        categoria_id = ""

    total_general = sum(d["total_deuda"] or 0 for d in deudas)

    return render(request, "pagos/deudores.html", {
        "deudas": deudas,
        "total_general": total_general,
        "categorias": Categoria.objects.all(),
        "categoria_seleccionada": categoria_id,
    })


@login_required(login_url="cuentas:login")
@require_POST
def enviar_recordatorio_pago(request, mensualidad_id):
    if not usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    mensualidad = get_object_or_404(
        Mensualidad.objects.select_related(
            "jugador",
            "jugador__apoderado",
            "jugador__perfil_usuario__usuario",
            "jugador__apoderado__perfil_usuario__usuario",
        ),
        pk=mensualidad_id,
    )
    if mensualidad.esta_pagada or not mensualidad.monto or mensualidad.monto <= 0:
        messages.warning(request, "Solo puedes recordar cuotas pendientes con monto asignado.")
        return redirect("pagos:pagos")

    jugador = mensualidad.jugador
    destinatario = ""
    if jugador.apoderado:
        destinatario = jugador.apoderado.correo
        if not destinatario and hasattr(jugador.apoderado, "perfil_usuario"):
            destinatario = jugador.apoderado.perfil_usuario.usuario.email
    else:
        destinatario = jugador.correo_contacto
        if not destinatario and hasattr(jugador, "perfil_usuario"):
            destinatario = jugador.perfil_usuario.usuario.email

    if not destinatario:
        messages.warning(
            request,
            "No hay un correo registrado para enviar el recordatorio. Actualiza los datos de contacto.",
        )
        return redirect("pagos:pagos")

    fecha_vencimiento = (
        mensualidad.fecha_vencimiento.strftime("%d/%m/%Y")
        if mensualidad.fecha_vencimiento
        else "sin fecha límite informada"
    )
    monto = f"${mensualidad.monto:,.0f}".replace(",", ".")
    enlace_acceso = request.build_absolute_uri(reverse("cuentas:login"))
    mensaje = (
        f"Hola,\n\nTe escribimos de Ayllu Basket para recordar que está pendiente "
        f"la mensualidad de {mensualidad.get_mes_display()} {mensualidad.anio} "
        f"de {jugador.nombre_completo}.\n\n"
        f"Monto: {monto}\nFecha límite: {fecha_vencimiento}\n\n"
        f"Puedes ingresar al portal para revisar el estado de cuenta: {enlace_acceso}\n\n"
        "Si ya realizaste el pago, puedes ignorar este mensaje o comunicarte con tesorería."
    )

    try:
        enviado = send_mail(
            subject="Recordatorio de mensualidad | Ayllu Basket",
            message=mensaje,
            from_email=None,
            recipient_list=[destinatario],
            fail_silently=False,
        )
    except (OSError, SMTPException):
        enviado = 0

    if enviado:
        messages.success(request, f"Recordatorio enviado a {destinatario}.")
    else:
        messages.error(request, "No se pudo enviar el recordatorio. Revisa la configuración del correo.")

    return redirect("pagos:pagos")


@login_required(login_url="cuentas:login")
def resumen_financiero(request):
    if not usuario_puede_ver_resumen_financiero(request):
        return redirect("cuentas:sin_permiso")

    hoy = timezone.localdate()
    cuotas = Mensualidad.objects.all()
    resumen = cuotas.aggregate(
        total_recaudado=Sum("monto", filter=Q(esta_pagada=True)),
        por_cobrar=Sum("monto", filter=Q(esta_pagada=False, monto__gt=0)),
        monto_vencido=Sum(
            "monto",
            filter=Q(
                esta_pagada=False,
                monto__gt=0,
                fecha_vencimiento__lt=hoy,
            ),
        ),
        cuotas_pagadas=Count("pk", filter=Q(esta_pagada=True)),
        cuotas_pendientes=Count(
            "pk",
            filter=Q(esta_pagada=False, monto__gt=0),
        ),
        cuotas_sin_monto=Count(
            "pk",
            filter=Q(esta_pagada=False) & (Q(monto__isnull=True) | Q(monto__lte=0)),
        ),
    )

    periodos = (
        cuotas.values("anio", "mes")
        .annotate(
            recaudado=Sum("monto", filter=Q(esta_pagada=True)),
            por_cobrar=Sum(
                "monto",
                filter=Q(esta_pagada=False, monto__gt=0),
            ),
            vencido=Sum(
                "monto",
                filter=Q(
                    esta_pagada=False,
                    monto__gt=0,
                    fecha_vencimiento__lt=hoy,
                ),
            ),
            pagadas=Count("pk", filter=Q(esta_pagada=True)),
            pendientes=Count(
                "pk",
                filter=Q(esta_pagada=False, monto__gt=0),
            ),
        )
        .order_by("-anio", "-mes")[:12]
    )

    return render(
        request,
        "pagos/resumen_financiero.html",
        {
            **resumen,
            "periodos": periodos,
            "hoy": hoy,
        },
    )