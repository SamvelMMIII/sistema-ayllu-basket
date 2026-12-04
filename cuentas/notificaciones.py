from django.contrib import messages as mensajes_django

from .models import Notificacion


def _agregar(request, mensaje, tipo, nivel, extra_tags, fail_silently):
    if request.user.is_authenticated:
        Notificacion.objects.create(
            usuario=request.user,
            mensaje=str(mensaje),
            tipo=tipo,
        )

    mensajes_django.add_message(
        request,
        nivel,
        mensaje,
        extra_tags=extra_tags,
        fail_silently=fail_silently,
    )


def success(request, message, extra_tags="", fail_silently=False):
    _agregar(
        request,
        message,
        Notificacion.Tipo.EXITO,
        mensajes_django.SUCCESS,
        extra_tags,
        fail_silently,
    )


def error(request, message, extra_tags="", fail_silently=False):
    _agregar(
        request,
        message,
        Notificacion.Tipo.ERROR,
        mensajes_django.ERROR,
        extra_tags,
        fail_silently,
    )


def warning(request, message, extra_tags="", fail_silently=False):
    _agregar(
        request,
        message,
        Notificacion.Tipo.ADVERTENCIA,
        mensajes_django.WARNING,
        extra_tags,
        fail_silently,
    )


def info(request, message, extra_tags="", fail_silently=False):
    _agregar(
        request,
        message,
        Notificacion.Tipo.INFORMACION,
        mensajes_django.INFO,
        extra_tags,
        fail_silently,
    )