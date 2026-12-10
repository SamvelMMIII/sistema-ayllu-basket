from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import forms, views


app_name = "cuentas"

urlpatterns = [
    path("iniciar-sesion/", views.iniciar_sesion, name="login"),
    path("cerrar-sesion/", views.cerrar_sesion, name="logout"),
    path("cambiar-contrasena/", views.cambiar_contrasena, name="cambiar_contrasena"),
    path("sin-permiso/", views.sin_permiso, name="sin_permiso"),
    path(
        "recuperar-contrasena/",
        auth_views.PasswordResetView.as_view(
            form_class=forms.RecuperarContrasenaForm,
            template_name="cuentas/autenticacion/recuperar_contrasena.html",
            email_template_name="cuentas/autenticacion/contrasena_correo.html",
            subject_template_name="cuentas/autenticacion/contrasena_asunto.txt",
            success_url=reverse_lazy("cuentas:password_reset_done"),
        ),
        name="password_reset",
    ),
    path(
        "recuperar-contrasena/enviado/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="cuentas/autenticacion/contrasena_enviada.html",
        ),
        name="password_reset_done",
    ),
    path(
        "restablecer-contrasena/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            form_class=forms.CambiarContrasenaForm,
            template_name="cuentas/autenticacion/contrasena_confirmar.html",
            success_url=reverse_lazy("cuentas:password_reset_complete"),
        ),
        name="password_reset_confirm",
    ),
    path(
        "restablecer-contrasena/completado/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="cuentas/autenticacion/contrasena_completada.html",
        ),
        name="password_reset_complete",
    ),
    path("notificaciones/", views.notificaciones, name="notificaciones"),
    path("notificaciones/<int:notificacion_id>/leida/", views.marcar_notificacion_leida, name="marcar_notificacion_leida"),
    path("notificaciones/marcar-todas-leidas/", views.marcar_todas_notificaciones_leidas, name="marcar_todas_notificaciones_leidas"),
    path("notificaciones/vaciar/", views.eliminar_todas_notificaciones, name="eliminar_todas_notificaciones"),
    path("notificaciones/<int:notificacion_id>/eliminar/", views.eliminar_notificacion, name="eliminar_notificacion"),
    path("usuarios/", views.UsuarioListView, name="usuario-list"),
    path("usuarios/crear/", views.UsuarioCreateView, name="usuario-create"),
    path("usuarios/<int:id>/editar/", views.UsuarioUpdateView, name="usuario-update"),
    path("usuarios/<int:id>/desactivar/", views.desactivar_cuenta, name="desactivar-cuenta"),
]