from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render

from cuentas import notificaciones as messages

from ..forms import PartidoForm, ResultadoPartidoForm
from ..models import Liga, Partido
from ..permisos import (
    _usuario_puede_administrar_ligas,
    _usuario_puede_consultar_competencias,
)
from gestion.permisos import _categorias_entrenador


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
    perfil = getattr(request.user, "perfil", None)
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        categorias_entrenador = _categorias_entrenador(request)
        if not liga.categorias.filter(pk__in=categorias_entrenador).exists():
            return redirect("cuentas:sin_permiso")
        partidos = partidos.filter(categoria__in=categorias_entrenador)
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
    perfil = getattr(request.user, "perfil", None)
    categorias_liga = liga.categorias.all()
    if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
        categorias_liga = categorias_liga.filter(
            pk__in=_categorias_entrenador(request)
        )
        if not categorias_liga.exists():
            return redirect("cuentas:sin_permiso")
    tablas = []

    for categoria in categorias_liga.order_by(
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