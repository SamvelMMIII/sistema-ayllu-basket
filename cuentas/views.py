from . import notificaciones as messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import InicioSesionForm
from .models import Notificacion


def iniciar_sesion(request):
    siguiente = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(
        siguiente,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        siguiente = ""

    if request.user.is_authenticated:
        return redirect(siguiente or "gestion:home")

    form = InicioSesionForm(request=request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect(siguiente or "gestion:home")

    return render(request, "cuentas/acceso.html", {"form": form, "next": siguiente})


@require_POST
def cerrar_sesion(request):
    logout(request)
    messages.success(request, "Se cerró la sesión.")
    return redirect("cuentas:login")


def sin_permiso(request):
    if not request.user.is_authenticated:
        return redirect("cuentas:login")
    return render(request, "cuentas/sin_permiso.html", status=403)

@login_required(login_url="cuentas:login")
def notificaciones(request):
    avisos = request.user.notificaciones.all()
    return render(
        request,
        "cuentas/notificaciones.html",
        {"notificaciones": avisos},
    )


@login_required(login_url="cuentas:login")
@require_POST
def marcar_notificacion_leida(request, notificacion_id):
    notificacion = get_object_or_404(
        Notificacion,
        pk=notificacion_id,
        usuario=request.user,
    )
    if notificacion.leida is False:
        notificacion.leida = True
        notificacion.save(update_fields=["leida"])

    return redirect("cuentas:notificaciones")

@login_required(login_url="cuentas:login")
@require_POST
def eliminar_notificacion(request, notificacion_id):
    notificacion = get_object_or_404(
        Notificacion,
        pk=notificacion_id,
        usuario=request.user,
        leida=True,
    )
    notificacion.delete()
    return redirect("cuentas:notificaciones")