from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from cuentas import notificaciones as messages

from ..forms import RegistrarPagoForm
from ..models import Categoria, Jugador, Mensualidad
from ..permisos import _usuario_puede_ver_pagos


@login_required(login_url="cuentas:login")
def pagos(request):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")
    
    ahora = timezone.localtime()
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
    
    mensualidades = Mensualidad.objects.select_related('jugador').all()
    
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
    
    return render(request, "gestion/pagos/pagos.html", {
        "mensualidades": mensualidades,
        "pendientes": pendientes,
        "pagadas": pagadas,
        "query": query,
        "categorias": Categoria.objects.order_by("nombre_categoria"), 
        "categoria_id": categoria_id,
    })


@login_required(login_url="cuentas:login")
def registrar_pago(request, mensualidad_id):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    mensualidad = get_object_or_404(Mensualidad, pk=mensualidad_id)
    if mensualidad.esta_pagada:
        messages.warning(request, "Esta mensualidad ya fue pagada.")
        return redirect("gestion:pagos")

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
            return redirect("gestion:pagos")
    else:
        form = RegistrarPagoForm(
            initial={"monto": mensualidad.monto}
        )

    return render(
        request,
        "gestion/pagos/registrar_pago.html",
        {"mensualidad": mensualidad, "form": form},
    )


@login_required(login_url="cuentas:login")
def historial_pagos_jugador(request, jugador_id):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    jugador = get_object_or_404(Jugador.objects.select_related('categoria'), pk=jugador_id)
    mensualidades = Mensualidad.objects.filter(jugador=jugador).order_by("-anio", "-mes")
    
    total_pagado = sum(m.monto for m in mensualidades if m.esta_pagada and m.monto)
    total_pendiente = sum(m.monto for m in mensualidades if not m.esta_pagada and m.monto)

    return render(request, "gestion/pagos/historial_jugador.html", {
        "jugador": jugador,
        "mensualidades": mensualidades,
        "total_pagado": total_pagado,
        "total_pendiente": total_pendiente,
    })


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
    return render(
        request,
        "gestion/pagos/mis_pagos.html",
        {"mensualidades": mensualidades},
    )


@login_required(login_url="cuentas:login")
def deudores(request):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    categoria_id = request.GET.get("categoria", "")

    deudas = Mensualidad.objects.filter(esta_pagada=False, monto__gt=0).values(
        'jugador__id', 'jugador__nombre_completo', 'jugador__rut_jugador', 
        'jugador__categoria__nombre_categoria', 'jugador__categoria__id',
        'jugador__apoderado__telefono', 'jugador__apoderado__nombre_completo'
    ).annotate(
        total_deuda=Sum('monto'), 
        meses_pendientes=Count('id')
    ).order_by('-total_deuda')

    if categoria_id.isdigit():
        deudas = deudas.filter(jugador__categoria__id=categoria_id)
    else:
        categoria_id = ""

    total_general = sum(d['total_deuda'] or 0 for d in deudas)

    return render(request, "gestion/pagos/deudores.html", {
        "deudas": deudas,
        "total_general": total_general,
        "categorias": Categoria.objects.all(),
        "categoria_seleccionada": categoria_id,
    })
