from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cuentas import notificaciones as messages

from ..forms import HistoriaClubForm, HitoClubForm
from ..models import HistoriaClub, HitoClub


def _puede_editar_historia(request):
    perfil = getattr(request.user, "perfil", None)
    return bool(
        request.user.is_superuser
        or (perfil and perfil.rol in ("presidente", "secretaria"))
    )


def _mostrar_hitos(request, form_historia=None):
    historia, _ = HistoriaClub.objects.get_or_create(
        pk=1,
        defaults={
            "titulo": "Una historia en equipo",
            "introduccion": "Historia y principales hitos de Ayllu Basket.",
        },
    )
    if form_historia is None:
        form_historia = HistoriaClubForm(instance=historia)

    return render(
        request,
        "gestion/historia/hitos.html",
        {
            "form_historia": form_historia,
            "hitos": HitoClub.objects.all(),
        },
    )


@login_required(login_url="cuentas:login")
def hitos_club(request):
    if not _puede_editar_historia(request):
        return redirect("cuentas:sin_permiso")
    return _mostrar_hitos(request)


@login_required(login_url="cuentas:login")
@require_POST
def editar_historia_club(request):
    if not _puede_editar_historia(request):
        return redirect("cuentas:sin_permiso")

    historia, _ = HistoriaClub.objects.get_or_create(
        pk=1,
        defaults={
            "titulo": "Una historia en equipo",
            "introduccion": "Historia y principales hitos de Ayllu Basket.",
        },
    )
    form = HistoriaClubForm(request.POST, instance=historia)
    if form.is_valid():
        form.save()
        messages.success(request, "La presentación del club quedó actualizada.")
        return redirect("gestion:hitos_club")

    return _mostrar_hitos(request, form_historia=form)


@login_required(login_url="cuentas:login")
def crear_hito(request):
    if not _puede_editar_historia(request):
        return redirect("cuentas:sin_permiso")

    form = HitoClubForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El hito quedó agregado a la historia del club.")
        return redirect("gestion:hitos_club")

    return render(
        request,
        "gestion/historia/hito_form.html",
        {"form": form, "es_nuevo": True},
    )


@login_required(login_url="cuentas:login")
def editar_hito(request, hito_id):
    if not _puede_editar_historia(request):
        return redirect("cuentas:sin_permiso")

    hito = get_object_or_404(HitoClub, pk=hito_id)
    form = HitoClubForm(request.POST or None, instance=hito)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "El hito quedó actualizado.")
        return redirect("gestion:hitos_club")

    return render(
        request,
        "gestion/historia/hito_form.html",
        {"form": form, "es_nuevo": False},
    )


@login_required(login_url="cuentas:login")
@require_POST
def eliminar_hito(request, hito_id):
    if not _puede_editar_historia(request):
        return redirect("cuentas:sin_permiso")

    hito = get_object_or_404(HitoClub, pk=hito_id)
    hito.delete()
    messages.success(request, "El hito se eliminó de la historia del club.")
    return redirect("gestion:hitos_club")