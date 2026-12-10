from django.contrib import messages as mensajes_django
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.db.models import Q
from . import notificaciones as messages
from .forms import ContrasenaCuentaForm, InicioSesionForm, UsuarioForm
from .models import Notificacion, PerfilUsuario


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


@login_required(login_url="cuentas:login")
def UsuarioListView(request):
    if not request.user.is_superuser:
        return redirect("cuentas:sin_permiso")
        
    query = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', '').strip()

    perfiles = PerfilUsuario.objects.select_related('usuario').exclude(
        rol__in=[PerfilUsuario.Rol.JUGADOR, PerfilUsuario.Rol.APODERADO]
    )

    if query:
        perfiles = perfiles.filter(
            Q(usuario__username__icontains=query) | 
            Q(usuario__first_name__icontains=query) |
            Q(usuario__last_name__icontains=query) |
            Q(rut__icontains=query)
        )
        
    if estado == 'activo':
        perfiles = perfiles.filter(usuario__is_active=True)
    elif estado == 'inactivo':
        perfiles = perfiles.filter(usuario__is_active=False)
        
    contexto = {
        'perfiles': perfiles,
        'query': query,
        'estado': estado
    }   
    return render(request, 'cuentas/usuarios/usuario_list.html', contexto)


@login_required(login_url="cuentas:login")
def UsuarioCreateView(request):
    if not request.user.is_superuser:
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = UsuarioForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['rut'],
                email=form.cleaned_data['email'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                password=form.cleaned_data['password']
            )
            perfil = form.save(commit=False)
            perfil.usuario = user
            perfil.save()
            
            messages.success(request, "usuario creado exitosamente")
            return redirect('cuentas:usuario-list')
    else:
        form = UsuarioForm()

    return render(request, 'cuentas/usuarios/usuario_form.html', {'form': form, 'action': 'Crear'})


@login_required(login_url="cuentas:login")
def UsuarioUpdateView(request, id):
    if not request.user.is_superuser:
        return redirect("cuentas:sin_permiso")

    perfil = get_object_or_404(PerfilUsuario, pk=id)
    user_django = perfil.usuario
    
    if request.method == "POST":
        form = UsuarioForm(request.POST, instance=perfil)
        if form.is_valid():
            user_django.username = form.cleaned_data['rut']
            user_django.email = form.cleaned_data['email']
            user_django.first_name = form.cleaned_data['first_name']
            user_django.last_name = form.cleaned_data['last_name']
            if form.cleaned_data['password']:
                user_django.set_password(form.cleaned_data['password'])
            user_django.save()
            
            form.save()
            
            messages.success(request, "Usuario modificado exitosamente")
            return redirect('cuentas:usuario-list')
    else:
        form = UsuarioForm(
            instance=perfil, 
            initial={
                'first_name': user_django.first_name,
                'last_name': user_django.last_name,
                'email': user_django.email
            }
        )

    return render(request, 'cuentas/usuarios/usuario_form.html', {'form': form, 'action': 'Modificar'})


@login_required(login_url="cuentas:login")
def desactivar_cuenta(request, id):
    if not request.user.is_superuser:
        return redirect("cuentas:sin_permiso")

    perfil = get_object_or_404(PerfilUsuario, pk=id)
    usuario = perfil.usuario

    if request.method == "POST":
        if usuario == request.user:
            messages.error(request, "No puedes desactivar tu propia cuenta")
            return redirect('cuentas:usuario-list')

        usuario.is_active = not usuario.is_active
        usuario.save()

        estado_texto = "activada" if usuario.is_active else "desactivada"
        messages.success(
            request, 
            f"La cuenta de {usuario.get_full_name() or usuario.username} ha sido {estado_texto} correctamente."
        )
        return redirect('cuentas:usuario-list')

    return render(request, 'cuentas/usuarios/desactivar_cuenta.html', {'perfil': perfil})