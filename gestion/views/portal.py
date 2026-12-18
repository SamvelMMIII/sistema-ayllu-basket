from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import redirect, render
from django.utils import timezone

from deportiva.models import Entrenamiento, Partido

from ..models import Apoderado, Categoria, Jugador, SolicitudInscripcion
from pagos.models import Mensualidad
from ..permisos import _categorias_entrenador


@login_required(login_url="cuentas:login")
def home(request):
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol in ("jugador", "apoderado"):
        jugadores = Jugador.objects.none()
        if perfil.rol == "jugador" and perfil.jugador_id:
            jugadores = Jugador.objects.filter(pk=perfil.jugador_id)
        elif perfil.rol == "apoderado" and perfil.apoderado_id:
            jugadores = Jugador.objects.filter(
                apoderado_id=perfil.apoderado_id
            )

        return render(
            request,
            "gestion/portal/home.html",
            {
                "es_cuenta_familiar": True,
                "es_jugador": perfil.rol == "jugador",
                "nombre_portal": request.user.get_full_name() or request.user.email,
                "jugadores_cuenta": jugadores.select_related("categoria"),
            },
        )

    if perfil and perfil.rol in ("entrenador", "secretaria"):
        hoy = timezone.localdate()
        hora_actual = timezone.localtime().time().replace(tzinfo=None)
        sesiones = Entrenamiento.objects.select_related("categoria").filter(
            Q(fecha__gt=hoy)
            | Q(fecha=hoy, hora_termino__gte=hora_actual)
        ).order_by("fecha", "hora_inicio")
        jugadores = Jugador.objects.all()
        if perfil.rol == "entrenador" and not request.user.is_superuser:
            categorias_entrenador = _categorias_entrenador(request)
            sesiones = sesiones.filter(categoria__in=categorias_entrenador)
            jugadores = jugadores.filter(categoria__in=categorias_entrenador)

        contexto = {
            "total_jugadores": jugadores.count(),
            "total_entrenamientos_proximos": sesiones.count(),
            "proximos_entrenamientos": sesiones[:5],
        }
        if perfil.rol == "entrenador":
            contexto["es_entrenador"] = True
        else:
            contexto.update({
                "es_secretaria": True,
                "total_solicitudes_pendientes": SolicitudInscripcion.objects.filter(
                    estado__in=(
                        SolicitudInscripcion.Estado.PENDIENTE,
                        SolicitudInscripcion.Estado.ENTREVISTA_PROGRAMADA,
                        SolicitudInscripcion.Estado.ENTREVISTA_REALIZADA,
                    )
                ).count(),
            })

        return render(request, "gestion/portal/home.html", contexto)

    if perfil and perfil.rol == "presidente":
        hoy = timezone.localdate()
        hora_actual = timezone.localtime().time().replace(tzinfo=None)
        sesiones = Entrenamiento.objects.select_related("categoria").filter(
            Q(fecha__gt=hoy)
            | Q(fecha=hoy, hora_termino__gte=hora_actual)
        ).order_by("fecha", "hora_inicio")
        partidos = Partido.objects.select_related(
            "categoria", "liga"
        ).filter(
            Q(fecha__gt=hoy) | Q(fecha=hoy, hora__gte=hora_actual)
        ).order_by("fecha", "hora")

        return render(
            request,
            "gestion/portal/home.html",
            {
                "es_presidente": True,
                "total_jugadores": Jugador.objects.count(),
                "total_categorias": Categoria.objects.count(),
                "total_entrenamientos_proximos": sesiones.count(),
                "total_partidos_proximos": partidos.count(),
                "total_actividades_proximas": sesiones.count() + partidos.count(),
                "proximos_entrenamientos": sesiones[:5],
                "proximos_partidos": partidos[:5],
            },
        )
    if perfil and perfil.rol == "tesorera":
        cuotas_pendientes = Mensualidad.objects.filter(
            esta_pagada=False,
            monto__gt=0,
        )
        monto_pendiente_total = cuotas_pendientes.aggregate(
            total=Sum("monto")
        )["total"] or 0

        return render(
            request,
            "gestion/portal/home.html",
            {
                "es_tesorera": True,
                "total_jugadores": Jugador.objects.count(),
                "total_cuotas_pendientes": cuotas_pendientes.count(),
                "monto_pendiente_total": monto_pendiente_total,
            },
        )
    return render(
        request,
        "gestion/portal/home.html",
        {
            "total_jugadores": Jugador.objects.count(),
            "total_categorias": Categoria.objects.count(),
            "total_apoderados": Apoderado.objects.count(),
        },
    )


@login_required(login_url="cuentas:login")
def calendario(request):
    perfil = getattr(request.user, "perfil", None)
    if not request.user.is_superuser and (
        not perfil
        or perfil.rol not in (
            "secretaria",
            "entrenador",
            "presidente",
            "jugador",
            "apoderado",
        )
    ):
        return redirect("cuentas:sin_permiso")
    es_cuenta_familiar = bool(
        perfil and perfil.rol in ("jugador", "apoderado")
    )
    categorias_jugadores = Jugador.objects.none().values_list(
        "categoria_id", flat=True
    )

    if perfil and perfil.rol == "jugador" and perfil.jugador_id:
        categorias_jugadores = Jugador.objects.filter(
            pk=perfil.jugador_id
        ).values_list("categoria_id", flat=True)
    elif perfil and perfil.rol == "apoderado" and perfil.apoderado_id:
        categorias_jugadores = Jugador.objects.filter(
            apoderado_id=perfil.apoderado_id
        ).values_list("categoria_id", flat=True)

    entrenamientos = Entrenamiento.objects.select_related("categoria")
    partidos = Partido.objects.select_related("categoria", "liga")

    if es_cuenta_familiar:
        entrenamientos = entrenamientos.filter(
            categoria_id__in=categorias_jugadores
        )
        partidos = partidos.filter(categoria_id__in=categorias_jugadores)
    elif not request.user.is_superuser and perfil and perfil.rol == "entrenador":
        categorias_entrenador = _categorias_entrenador(request)
        entrenamientos = entrenamientos.filter(
            categoria__in=categorias_entrenador
        )
        partidos = partidos.filter(categoria__in=categorias_entrenador)

    eventos = []
    for entrenamiento in entrenamientos:
        eventos.append(
            {
                "title": entrenamiento.categoria.nombre_categoria,
                "start": (
                    f"{entrenamiento.fecha.isoformat()}T"
                    f"{entrenamiento.hora_inicio.strftime('%H:%M:%S')}"
                ),
                "end": (
                    f"{entrenamiento.fecha.isoformat()}T"
                    f"{entrenamiento.hora_termino.strftime('%H:%M:%S')}"
                ),
                "color": "#e99058",
                "contrastColor": "#49121a",
                "extendedProps": {
                    "categoria": entrenamiento.categoria.nombre_categoria,
                    "recinto": entrenamiento.recinto,
                    "tipo": "Entrenamiento",
                },
            }
        )

    for partido in partidos:
        eventos.append(
            {
                "title": f"vs. {partido.rival}",
                "start": (
                    f"{partido.fecha.isoformat()}T"
                    f"{partido.hora.strftime('%H:%M:%S')}"
                ),
                "color": "#681c25",
                "contrastColor": "#ffffff",
                "extendedProps": {
                    "categoria": partido.categoria.nombre_categoria,
                    "liga": partido.liga.nombre,
                    "recinto": partido.recinto,
                    "tipo": "Partido",
                },
            }
        )

    return render(
        request,
        "gestion/portal/calendario.html",
        {"eventos": eventos},
    )


@login_required(login_url="cuentas:login")
def usuarios(request):
    if not request.user.is_superuser:
        return redirect("cuentas:sin_permiso")
    return redirect("admin:cuentas_perfilusuario_changelist")