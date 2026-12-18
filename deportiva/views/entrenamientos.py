from django.contrib import messages as mensajes_django
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cuentas import notificaciones as messages
from gestion.models import Categoria, Jugador
from gestion.permisos import _categorias_entrenador

from ..forms import EntrenamientoForm
from ..models import AsistenciaEntrenamiento, Entrenamiento
from ..permisos import (
    _usuario_puede_administrar_entrenamientos,
    _usuario_puede_consultar_competencias,
    _usuario_puede_registrar_asistencia,
)


@login_required(login_url="cuentas:login")
def entrenamientos(request):
    if not _usuario_puede_consultar_competencias(request):
        return redirect("cuentas:sin_permiso")

    sesiones = Entrenamiento.objects.select_related("categoria")
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        sesiones = sesiones.filter(categoria__in=_categorias_entrenador(request))
    sesiones = list(
        sesiones.order_by("fecha", "hora_inicio", "categoria__nombre_categoria")
    )
    fecha_actual = timezone.localdate()
    hora_actual = timezone.localtime().time().replace(tzinfo=None)
    for sesion in sesiones:
        sesion.asistencia_disponible = (
            sesion.fecha < fecha_actual
            or (
                sesion.fecha == fecha_actual
                and sesion.hora_inicio <= hora_actual
            )
        )

    return render(
        request,
        "deportiva/entrenamientos/entrenamientos.html",
        {
            "entrenamientos": sesiones,
            "puede_administrar": _usuario_puede_administrar_entrenamientos(
                request
            ),
            "puede_registrar_asistencia": (
                _usuario_puede_registrar_asistencia(request)
            ),
        },
    )


@login_required(login_url="cuentas:login")
def historial_asistencia(request):
    if not _usuario_puede_consultar_competencias(request):
        return redirect("cuentas:sin_permiso")

    busqueda = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "").strip()

    asistencias = (
        AsistenciaEntrenamiento.objects
        .select_related(
            "jugador",
            "jugador__categoria",
            "entrenamiento",
        )
        .order_by(
            "-entrenamiento__fecha",
            "-entrenamiento__hora_inicio",
            "jugador__nombre_completo",
        )
    )
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        asistencias = asistencias.filter(
            entrenamiento__categoria__in=_categorias_entrenador(request)
        )

    if busqueda:
        asistencias = asistencias.filter(
            Q(jugador__nombre_completo__icontains=busqueda)
            | Q(jugador__rut_jugador__icontains=busqueda)
        )

    if categoria_id.isdigit():
        asistencias = asistencias.filter(
            jugador__categoria_id=categoria_id,
        )
    else:
        categoria_id = ""

    total_registros = asistencias.count()
    presentes = asistencias.filter(asistio=True).count()
    ausentes = total_registros - presentes
    porcentaje_asistencia = (
        round(presentes * 100 / total_registros)
        if total_registros
        else 0
    )

    return render(
        request,
        "deportiva/entrenamientos/historial_asistencia.html",
        {
            "asistencias": asistencias,
            "categorias": (
                _categorias_entrenador(request).order_by("nombre_categoria")
                if perfil and perfil.rol == "entrenador" and not request.user.is_superuser
                else Categoria.objects.order_by("nombre_categoria")
            ),
            "busqueda": busqueda,
            "categoria_id": categoria_id,
            "total_registros": total_registros,
            "presentes": presentes,
            "ausentes": ausentes,
            "porcentaje_asistencia": porcentaje_asistencia,
        },
    )


@login_required(login_url="cuentas:login")
def mi_asistencia(request):
    perfil = getattr(request.user, "perfil", None)
    if not perfil or perfil.rol not in ("jugador", "apoderado"):
        return redirect("cuentas:sin_permiso")

    jugadores = Jugador.objects.none()
    if perfil.rol == "jugador" and perfil.jugador_id:
        jugadores = Jugador.objects.filter(pk=perfil.jugador_id)
    elif perfil.rol == "apoderado" and perfil.apoderado_id:
        jugadores = Jugador.objects.filter(apoderado_id=perfil.apoderado_id)

    asistencias = (
        AsistenciaEntrenamiento.objects
        .filter(jugador__in=jugadores)
        .select_related(
            "jugador",
            "entrenamiento",
            "entrenamiento__categoria",
        )
        .order_by(
            "-entrenamiento__fecha",
            "-entrenamiento__hora_inicio",
            "jugador__nombre_completo",
        )
    )
    return render(
        request,
        "deportiva/entrenamientos/mi_asistencia.html",
        {"asistencias": asistencias},
    )


@login_required(login_url="cuentas:login")
def crear_entrenamiento(request):
    if not _usuario_puede_administrar_entrenamientos(request):
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = EntrenamientoForm(request.POST, request=request)
    else:
        form = EntrenamientoForm(request=request)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El entrenamiento fue planificado.")
        return redirect("deportiva:entrenamientos")

    return render(
        request,
        "deportiva/entrenamientos/entrenamiento_form.html",
        {"form": form},
    )


@login_required(login_url="cuentas:login")
def editar_entrenamiento(request, entrenamiento_id):
    if not _usuario_puede_administrar_entrenamientos(request):
        return redirect("cuentas:sin_permiso")

    entrenamientos = Entrenamiento.objects.all()
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        entrenamientos = entrenamientos.filter(
            categoria__in=_categorias_entrenador(request)
        )
    entrenamiento = get_object_or_404(entrenamientos, pk=entrenamiento_id)
    if request.method == "POST":
        form = EntrenamientoForm(
            request.POST,
            instance=entrenamiento,
            request=request,
        )
    else:
        form = EntrenamientoForm(instance=entrenamiento, request=request)

    if request.method == "POST" and form.is_valid():
        if form.has_changed():
            form.save()
            messages.success(request, "El entrenamiento fue actualizado.")
        else:
            mensajes_django.info(request, "No hubo cambios que guardar.")
        return redirect("deportiva:entrenamientos")

    return render(
        request,
        "deportiva/entrenamientos/entrenamiento_form.html",
        {
            "form": form,
            "entrenamiento": entrenamiento,
        },
    )


@login_required(login_url="cuentas:login")
@require_POST
def eliminar_entrenamiento(request, entrenamiento_id):
    if not _usuario_puede_administrar_entrenamientos(request):
        return redirect("cuentas:sin_permiso")

    entrenamientos = Entrenamiento.objects.all()
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        entrenamientos = entrenamientos.filter(
            categoria__in=_categorias_entrenador(request)
        )
    entrenamiento = get_object_or_404(entrenamientos, pk=entrenamiento_id)
    entrenamiento.delete()
    messages.success(request, "El entrenamiento fue eliminado.")
    return redirect("deportiva:entrenamientos")


@login_required(login_url="cuentas:login")
def registrar_asistencia(request, entrenamiento_id):
    if not _usuario_puede_registrar_asistencia(request):
        return redirect("cuentas:sin_permiso")

    entrenamientos = Entrenamiento.objects.select_related("categoria")
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        entrenamientos = entrenamientos.filter(
            categoria__in=_categorias_entrenador(request)
        )
    entrenamiento = get_object_or_404(entrenamientos, pk=entrenamiento_id)
    ahora = timezone.localtime()
    entrenamiento_futuro = (
        entrenamiento.fecha > timezone.localdate()
        or (
            entrenamiento.fecha == timezone.localdate()
            and entrenamiento.hora_inicio > ahora.time().replace(tzinfo=None)
        )
    )
    if entrenamiento_futuro:
        messages.warning(
            request,
            "La asistencia estar\u00e1 disponible cuando comience el entrenamiento.",
        )
        return redirect("deportiva:entrenamientos")
    jugadores = list(
        Jugador.objects
        .filter(categoria=entrenamiento.categoria)
        .order_by("nombre_completo")
    )

    if request.method == "POST":
        estados_seleccionados = {
            jugador.pk: request.POST.get(f"asistencia_{jugador.pk}", "")
            for jugador in jugadores
        }
        opciones_validas = {"presente", "ausente"}
        if any(
            estado not in opciones_validas
            for estado in estados_seleccionados.values()
        ):
            messages.error(
                request,
                "Selecciona Presente o Ausente para cada jugador.",
            )
        else:
            hubo_cambios = False
            with transaction.atomic():
                for jugador in jugadores:
                    asistio = estados_seleccionados[jugador.pk] == "presente"
                    asistencia, creada = AsistenciaEntrenamiento.objects.get_or_create(
                        entrenamiento=entrenamiento,
                        jugador=jugador,
                        defaults={"asistio": asistio},
                    )
                    if creada:
                        hubo_cambios = True
                    elif asistencia.asistio != asistio:
                        asistencia.asistio = asistio
                        asistencia.save(update_fields=["asistio"])
                        hubo_cambios = True

            if hubo_cambios:
                messages.success(request, "La asistencia fue guardada.")
            return redirect(
                "deportiva:registrar_asistencia",
                entrenamiento_id=entrenamiento.pk,
            )

    if request.method != "POST":
        asistencias_guardadas = {
            asistencia.jugador_id: asistencia.asistio
            for asistencia in AsistenciaEntrenamiento.objects.filter(
                entrenamiento=entrenamiento,
            )
        }
        estados_seleccionados = {
            jugador.pk: (
                "presente" if asistencias_guardadas[jugador.pk] else "ausente"
            )
            if jugador.pk in asistencias_guardadas
            else ""
            for jugador in jugadores
        }

    lista_jugadores = [
        {
            "jugador": jugador,
            "estado": estados_seleccionados[jugador.pk],
        }
        for jugador in jugadores
    ]

    return render(
        request,
        "deportiva/entrenamientos/asistencia_form.html",
        {
            "entrenamiento": entrenamiento,
            "jugadores": lista_jugadores,
        },
    )