from django.contrib import messages as mensajes_django
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from . import notificaciones as messages
from .forms import (
    ContrasenaCuentaForm,
    InicioSesionForm,
    PerfilCuentaForm,
    UsuarioForm,
)
from .models import PerfilUsuario



@login_required(login_url="cuentas:login")
def editar_perfil(request):
    perfil = PerfilUsuario.objects.select_related("jugador", "apoderado").filter(
        usuario=request.user,
    ).first()

    nombre_completo = request.user.get_full_name()
    correo = request.user.email
    telefono = perfil.telefono if perfil else ""

    if perfil and perfil.jugador:
        nombre_completo = perfil.jugador.nombre_completo
        correo = perfil.jugador.correo_contacto or correo
        telefono = perfil.jugador.telefono or telefono
    elif perfil and perfil.apoderado:
        nombre_completo = perfil.apoderado.nombre_completo
        correo = perfil.apoderado.correo or correo
        telefono = perfil.apoderado.telefono or telefono

    partes_nombre = nombre_completo.strip().split(maxsplit=1)
    datos_iniciales = {
        "nombres": partes_nombre[0] if partes_nombre else "",
        "apellidos": partes_nombre[1] if len(partes_nombre) > 1 else "",
        "correo": correo,
        "telefono": telefono,
    }
    form = PerfilCuentaForm(
        request.POST or None,
        initial=datos_iniciales,
        mostrar_telefono=bool(perfil),
    )

    if request.method == "POST" and form.is_valid():
        nombres = form.cleaned_data["nombres"].strip()
        apellidos = form.cleaned_data["apellidos"].strip()
        nombre_completo = f"{nombres} {apellidos}".strip()
        correo = form.cleaned_data["correo"]

        with transaction.atomic():
            request.user.first_name = nombres
            request.user.last_name = apellidos
            request.user.email = correo
            request.user.save(update_fields=["first_name", "last_name", "email"])

            if perfil:
                perfil.telefono = form.cleaned_data.get("telefono", perfil.telefono)
                perfil.save(update_fields=["telefono"])

                if perfil.jugador:
                    jugador = perfil.jugador
                    jugador.nombre_completo = nombre_completo
                    jugador.correo_contacto = correo
                    jugador.telefono = perfil.telefono
                    jugador.save(
                        update_fields=["nombre_completo", "correo_contacto", "telefono"]
                    )
                elif perfil.apoderado:
                    apoderado = perfil.apoderado
                    apoderado.nombre_completo = nombre_completo
                    apoderado.correo = correo
                    apoderado.telefono = perfil.telefono
                    apoderado.save(
                        update_fields=["nombre_completo", "correo", "telefono"]
                    )
                    apoderado.jugador_set.update(correo_contacto=correo)

        messages.success(request, "Los datos de tu perfil fueron actualizados.")
        return redirect("cuentas:perfil")

    return render(
        request,
        "cuentas/perfil/editar_perfil.html",
        {"form": form, "perfil": perfil},
    )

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
@require_POST
def eliminar_todas_notificaciones(request):
    request.user.notificaciones.all().delete()
    mensajes_django.success(request, "Se vaciaron tus notificaciones.")
    siguiente = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        siguiente,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        siguiente = "gestion:home"
    return redirect(siguiente)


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