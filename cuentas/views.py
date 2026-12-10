from django.contrib import messages as mensajes_django
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from . import notificaciones as messages
from .forms import ContrasenaCuentaForm, InicioSesionForm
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

    return render(request, "cuentas/autenticacion/acceso.html", {"form": form, "next": siguiente})


@require_POST
def cerrar_sesion(request):
    logout(request)
    mensajes_django.success(request, "Se cerró la sesión.")
    return redirect("cuentas:login")


def sin_permiso(request):
    if not request.user.is_authenticated:
        return redirect("cuentas:login")
    return render(request, "cuentas/sin_permiso.html", status=403)


@login_required(login_url="cuentas:login")
def cambiar_contrasena(request):
    form = ContrasenaCuentaForm(
        request.user,
        request.POST or None,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, "Tu contraseña fue actualizada.")
        return redirect("gestion:home")

    return render(
        request,
        "cuentas/autenticacion/cambiar_contrasena.html",
        {"form": form},
    )

@login_required(login_url="cuentas:login")
def notificaciones(request):
    messages.limitar_historial(request.user)
    avisos = request.user.notificaciones.all()
    return render(
        request,
        "cuentas/notificaciones/notificaciones.html",
        {
            "notificaciones": avisos,
            "notificaciones_pendientes": avisos.filter(leida=False).count(),
        },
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
def marcar_todas_notificaciones_leidas(request):
    actualizadas = request.user.notificaciones.filter(leida=False).update(leida=True)
    if actualizadas:
        mensajes_django.success(
            request,
            "Todas las notificaciones quedaron como leídas.",
        )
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


@login_required(login_url="cuentas:login")
@require_POST
def eliminar_todas_notificaciones(request):
    request.user.notificaciones.all().delete()
    mensajes_django.success(request, "Se vació el historial de notificaciones.")
    return redirect("cuentas:notificaciones")