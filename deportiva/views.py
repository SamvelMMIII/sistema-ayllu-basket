from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .forms import LigaForm, TemporadaForm
from .models import Liga, Temporada


def _usuario_puede_administrar_ligas(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "secretaria")


@login_required(login_url="cuentas:login")
def ligas(request):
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
            "puede_administrar": _usuario_puede_administrar_ligas(request),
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
    liga.delete()
    messages.success(request, "La liga fue eliminada.")
    return redirect("deportiva:ligas")