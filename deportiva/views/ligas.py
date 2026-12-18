from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from cuentas import notificaciones as messages
from gestion.models import Categoria, Jugador

from ..forms import LigaForm, TemporadaForm
from ..models import Liga, Temporada
from ..permisos import (
    _usuario_puede_administrar_ligas,
    _usuario_puede_consultar_competencias,
)
from gestion.permisos import _categorias_entrenador


@login_required(login_url="cuentas:login")
def ligas(request):
    puede_ver_competencias = _usuario_puede_consultar_competencias(request)
    if not puede_ver_competencias:
        return redirect("cuentas:sin_permiso")

    puede_administrar = _usuario_puede_administrar_ligas(request)
    ligas_registradas = (
        Liga.objects
        .select_related("temporada")
        .prefetch_related("categorias")
    )
    temporadas = Temporada.objects.prefetch_related("ligas")
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        categorias_entrenador = _categorias_entrenador(request)
        ligas_registradas = ligas_registradas.filter(
            categorias__in=categorias_entrenador
        ).distinct()
        temporadas = temporadas.filter(
            ligas__categorias__in=categorias_entrenador
        ).distinct()
    return render(
        request,
        "deportiva/competencia/ligas.html",
        {
            "ligas": ligas_registradas,
            "temporadas": temporadas,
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
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        categorias = categorias.filter(pk__in=_categorias_entrenador(request))
        if not categorias.exists():
            return redirect("cuentas:sin_permiso")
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