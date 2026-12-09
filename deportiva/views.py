from cuentas import notificaciones as messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from gestion.models import Categoria, Jugador

from .forms import (
    EntrenamientoForm,
    LigaForm,
    PartidoForm,
    ResultadoPartidoForm,
    TemporadaForm,
)

from .models import (
    AsistenciaEntrenamiento,
    Entrenamiento,
    Liga,
    Partido,
    Temporada,
)


def _usuario_puede_administrar_ligas(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "secretaria")


def _usuario_puede_consultar_competencias(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(
        perfil
        and perfil.rol in ("secretaria", "tesorera", "entrenador")
    )

@login_required(login_url="cuentas:login")
def ligas(request):
    puede_administrar = _usuario_puede_administrar_ligas(request)
    puede_ver_competencias = _usuario_puede_consultar_competencias(request)
    return render(
        request,
        "deportiva/competencia/ligas.html",
        {
            "ligas": (
                Liga.objects
                .select_related("temporada")
                .prefetch_related("categorias")
            ),
            "temporadas": Temporada.objects.prefetch_related("ligas"),
            "puede_administrar": puede_administrar,
            "puede_ver_competencias": puede_ver_competencias,
        },
    )


@login_required(login_url="cuentas:login")
def crear_temporada(request):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = TemporadaForm(request.POST)
    else:
        form = TemporadaForm()

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La temporada fue creada.")
        return redirect("deportiva:ligas")

    return render(
        request,
        "deportiva/competencia/temporada_form.html",
        {"form": form},
    )


@login_required(login_url="cuentas:login")
def editar_temporada(request, temporada_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    temporada = get_object_or_404(Temporada, pk=temporada_id)
    if request.method == "POST":
        form = TemporadaForm(request.POST, instance=temporada)
    else:
        form = TemporadaForm(instance=temporada)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La temporada fue actualizada.")
        return redirect("deportiva:ligas")

    return render(
        request,
        "deportiva/competencia/temporada_form.html",
        {"form": form, "temporada": temporada},
    )


@login_required(login_url="cuentas:login")
@require_POST
def eliminar_temporada(request, temporada_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    temporada = get_object_or_404(Temporada, pk=temporada_id)
    if temporada.ligas.exists():
        messages.error(
            request,
            "No se puede eliminar una temporada que tiene ligas asociadas.",
        )
        return redirect("deportiva:ligas")

    try:
        temporada.delete()
    except ProtectedError:
        messages.error(
            request,
            "No se puede eliminar una temporada que tiene ligas asociadas.",
        )
    else:
        messages.success(request, "La temporada fue eliminada.")
    return redirect("deportiva:ligas")


@login_required(login_url="cuentas:login")
def crear_liga(request):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")
    if not Temporada.objects.exists():
        messages.error(request, "Primero debes crear una temporada.")
        return redirect("deportiva:ligas")

    if request.method == "POST":
        form = LigaForm(request.POST)
    else:
        form = LigaForm()

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La liga fue creada.")
        return redirect("deportiva:ligas")

    return render(
        request,
        "deportiva/competencia/liga_form.html",
        {"form": form},
    )


@login_required(login_url="cuentas:login")
def editar_liga(request, liga_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(Liga, pk=liga_id)
    if request.method == "POST":
        form = LigaForm(request.POST, instance=liga)
    else:
        form = LigaForm(instance=liga)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La liga fue actualizada.")
        return redirect("deportiva:ligas")

    return render(
        request,
        "deportiva/competencia/liga_form.html",
        {"form": form, "liga": liga},
    )


@login_required(login_url="cuentas:login")
@require_POST
def eliminar_liga(request, liga_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(Liga, pk=liga_id)
    if liga.partidos.exists():
        messages.error(
            request,
            "No se puede eliminar una liga que tiene partidos programados.",
        )
        return redirect("deportiva:ligas")

    liga.delete()
    messages.success(request, "La liga fue eliminada.")
    return redirect("deportiva:ligas")


@login_required(login_url="cuentas:login")
def nomina_liga(request, liga_id):
    if not _usuario_puede_consultar_competencias(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(
        Liga.objects.select_related("temporada"),
        pk=liga_id,
    )
    anio_temporada = liga.temporada.fecha_inicio.year
    categorias = liga.categorias.order_by("edad_minima", "nombre_categoria")
    grupos_nomina = []
    total_jugadores = 0
    total_elegibles = 0
    total_por_revisar = 0

    for categoria in categorias:
        registros = []
        elegibles_categoria = 0
        jugadores = (
            Jugador.objects
            .filter(categoria=categoria)
            .order_by("nombre_completo")
        )

        for jugador in jugadores:
            motivos = []
            anio_nacimiento = jugador.fecha_nacimiento.year

            if categoria.edad_maxima is not None:
                anio_minimo = anio_temporada - categoria.edad_maxima
                anio_maximo = anio_temporada - categoria.edad_minima
                if not anio_minimo <= anio_nacimiento <= anio_maximo:
                    motivos.append(
                        f"El año de nacimiento debe estar entre "
                        f"{anio_minimo} y {anio_maximo}."
                    )
            else:
                anio_maximo = anio_temporada - categoria.edad_minima
                if anio_nacimiento > anio_maximo:
                    motivos.append(
                        f"Debe haber nacido en {anio_maximo} o antes."
                    )

            if categoria.rama != "mixta" and jugador.rama != categoria.rama:
                motivos.append("La rama del jugador no coincide con la categoría.")

            es_elegible = not motivos
            if es_elegible:
                elegibles_categoria += 1

            registros.append(
                {
                    "jugador": jugador,
                    "anio_nacimiento": anio_nacimiento,
                    "es_elegible": es_elegible,
                    "motivo": " ".join(motivos),
                }
            )

        grupos_nomina.append(
            {
                "categoria": categoria,
                "registros": registros,
                "total": len(registros),
                "elegibles": elegibles_categoria,
                "por_revisar": len(registros) - elegibles_categoria,
            }
        )
        total_jugadores += len(registros)
        total_elegibles += elegibles_categoria
        total_por_revisar += len(registros) - elegibles_categoria

    return render(
        request,
        "deportiva/competencia/nomina.html",
        {
            "liga": liga,
            "grupos_nomina": grupos_nomina,
            "anio_temporada": anio_temporada,
            "total_jugadores": total_jugadores,
            "total_elegibles": total_elegibles,
            "total_por_revisar": total_por_revisar,
        },
    )


@login_required(login_url="cuentas:login")
def partidos_liga(request, liga_id):
    if not _usuario_puede_consultar_competencias(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(
        Liga.objects.select_related("temporada").prefetch_related("categorias"),
        pk=liga_id,
    )
    partidos = (
        liga.partidos
        .select_related("categoria")
        .order_by("fecha", "hora", "categoria__nombre_categoria")
    )
    return render(
        request,
        "deportiva/competencia/partidos.html",
        {
            "liga": liga,
            "partidos": partidos,
            "puede_administrar": _usuario_puede_administrar_ligas(request),
        },
    )


@login_required(login_url="cuentas:login")
def crear_partido(request, liga_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(Liga, pk=liga_id)
    if not liga.categorias.exists():
        messages.error(
            request,
            "Asocia al menos una categoría a la liga antes de programar partidos.",
        )
        return redirect("deportiva:partidos_liga", liga_id=liga.pk)

    if request.method == "POST":
        form = PartidoForm(liga, request.POST)
    else:
        form = PartidoForm(liga)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El partido fue programado.")
        return redirect("deportiva:partidos_liga", liga_id=liga.pk)

    return render(
        request,
        "deportiva/competencia/partido_form.html",
        {"form": form, "liga": liga},
    )


@login_required(login_url="cuentas:login")
def editar_partido(request, liga_id, partido_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(Liga, pk=liga_id)
    partido = get_object_or_404(Partido, pk=partido_id, liga=liga)
    if request.method == "POST":
        form = PartidoForm(liga, request.POST, instance=partido)
    else:
        form = PartidoForm(liga, instance=partido)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "La programación del partido fue actualizada.")
        return redirect("deportiva:partidos_liga", liga_id=liga.pk)

    return render(
        request,
        "deportiva/competencia/partido_form.html",
        {"form": form, "liga": liga, "partido": partido},
    )


@login_required(login_url="cuentas:login")
@require_POST
def eliminar_partido(request, liga_id, partido_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(Liga, pk=liga_id)
    partido = get_object_or_404(Partido, pk=partido_id, liga=liga)
    partido.delete()
    messages.success(request, "El partido fue eliminado de la programación.")
    return redirect("deportiva:partidos_liga", liga_id=liga.pk)

def _calcular_posiciones(partidos):
    equipos = {}

    for partido in partidos:
        resultados = [
            ("Ayllu Basket", partido.puntos_ayllu, partido.puntos_rival),
            (partido.rival, partido.puntos_rival, partido.puntos_ayllu),
        ]

        for nombre, puntos_favor, puntos_contra in resultados:
            clave = nombre.strip().casefold()
            if clave not in equipos:
                equipos[clave] = {
                    "nombre": nombre.strip(),
                    "jugados": 0,
                    "ganados": 0,
                    "perdidos": 0,
                    "puntos_favor": 0,
                    "puntos_contra": 0,
                }

            equipo = equipos[clave]
            equipo["jugados"] += 1
            equipo["puntos_favor"] += puntos_favor
            equipo["puntos_contra"] += puntos_contra

            if puntos_favor > puntos_contra:
                equipo["ganados"] += 1
            else:
                equipo["perdidos"] += 1

    posiciones = list(equipos.values())
    for equipo in posiciones:
        equipo["diferencia"] = (
            equipo["puntos_favor"] - equipo["puntos_contra"]
        )

    posiciones.sort(
        key=lambda equipo: (
            -equipo["ganados"],
            -equipo["diferencia"],
            -equipo["puntos_favor"],
            equipo["nombre"].casefold(),
        )
    )

    for numero, equipo in enumerate(posiciones, start=1):
        equipo["puesto"] = numero

    return posiciones


@login_required(login_url="cuentas:login")
def registrar_resultado(request, liga_id, partido_id):
    if not _usuario_puede_administrar_ligas(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(Liga, pk=liga_id)
    partido = get_object_or_404(Partido, pk=partido_id, liga=liga)

    if request.method == "POST":
        form = ResultadoPartidoForm(request.POST, instance=partido)
    else:
        form = ResultadoPartidoForm(instance=partido)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El resultado fue guardado.")
        return redirect("deportiva:partidos_liga", liga_id=liga.pk)

    return render(
        request,
        "deportiva/competencia/resultado_form.html",
        {
            "form": form,
            "liga": liga,
            "partido": partido,
        },
    )


@login_required(login_url="cuentas:login")
def posiciones_liga(request, liga_id):
    if not _usuario_puede_consultar_competencias(request):
        return redirect("cuentas:sin_permiso")

    liga = get_object_or_404(
        Liga.objects.select_related("temporada").prefetch_related("categorias"),
        pk=liga_id,
    )
    tablas = []

    for categoria in liga.categorias.order_by(
        "edad_minima",
        "nombre_categoria",
    ):
        partidos = liga.partidos.filter(
            categoria=categoria,
            puntos_ayllu__isnull=False,
            puntos_rival__isnull=False,
        ).order_by("fecha", "hora")
        tablas.append(
            {
                "categoria": categoria,
                "posiciones": _calcular_posiciones(partidos),
                "partidos_registrados": partidos.count(),
            }
        )

    return render(
        request,
        "deportiva/competencia/posiciones.html",
        {
            "liga": liga,
            "tablas": tablas,
            "puede_administrar": _usuario_puede_administrar_ligas(request),
        },
    )



def _usuario_puede_administrar_entrenamientos(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(
        perfil
        and perfil.rol in ("secretaria", "entrenador")
    )


def _usuario_puede_registrar_asistencia(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "entrenador")


@login_required(login_url="cuentas:login")
def entrenamientos(request):
    if not _usuario_puede_consultar_competencias(request):
        return redirect("cuentas:sin_permiso")

    sesiones = list(
        Entrenamiento.objects
        .select_related("categoria")
        .order_by("fecha", "hora_inicio", "categoria__nombre_categoria")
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
            "categorias": Categoria.objects.order_by("nombre_categoria"),
            "busqueda": busqueda,
            "categoria_id": categoria_id,
            "total_registros": total_registros,
            "presentes": presentes,
            "ausentes": ausentes,
            "porcentaje_asistencia": porcentaje_asistencia,
        },
    )


@login_required(login_url="cuentas:login")
def crear_entrenamiento(request):
    if not _usuario_puede_administrar_entrenamientos(request):
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = EntrenamientoForm(request.POST)
    else:
        form = EntrenamientoForm()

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

    entrenamiento = get_object_or_404(
        Entrenamiento,
        pk=entrenamiento_id,
    )
    if request.method == "POST":
        form = EntrenamientoForm(
            request.POST,
            instance=entrenamiento,
        )
    else:
        form = EntrenamientoForm(instance=entrenamiento)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El entrenamiento fue actualizado.")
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

    entrenamiento = get_object_or_404(
        Entrenamiento,
        pk=entrenamiento_id,
    )
    entrenamiento.delete()
    messages.success(request, "El entrenamiento fue eliminado.")
    return redirect("deportiva:entrenamientos")


@login_required(login_url="cuentas:login")
def registrar_asistencia(request, entrenamiento_id):
    if not _usuario_puede_registrar_asistencia(request):
        return redirect("cuentas:sin_permiso")

    entrenamiento = get_object_or_404(
        Entrenamiento.objects.select_related("categoria"),
        pk=entrenamiento_id,
    )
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
            with transaction.atomic():
                for jugador in jugadores:
                    asistio = estados_seleccionados[jugador.pk] == "presente"
                    asistencia, creada = AsistenciaEntrenamiento.objects.get_or_create(
                        entrenamiento=entrenamiento,
                        jugador=jugador,
                        defaults={"asistio": asistio},
                    )
                    if not creada and asistencia.asistio != asistio:
                        asistencia.asistio = asistio
                        asistencia.save(update_fields=["asistio"])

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