from django.contrib import messages as mensajes_django

from .models import Notificacion

LIMITE_HISTORIAL = 20


def limitar_historial(usuario):
    Notificacion.objects.filter(usuario=usuario).exclude(
        tipo__in=(Notificacion.Tipo.EXITO, Notificacion.Tipo.INFORMACION)
    ).delete()

    notificaciones_recientes = (
        Notificacion.objects
        .filter(
            usuario=usuario,
            tipo__in=(Notificacion.Tipo.EXITO, Notificacion.Tipo.INFORMACION),
        )
        .order_by("-fecha_creacion", "-pk")
        .values_list("pk", flat=True)[:LIMITE_HISTORIAL]
    )
    Notificacion.objects.filter(usuario=usuario).exclude(
        pk__in=notificaciones_recientes
    ).delete()


def _agregar(request, mensaje, tipo, nivel, extra_tags, fail_silently):
    if request.user.is_authenticated and tipo in (
        Notificacion.Tipo.EXITO,
        Notificacion.Tipo.INFORMACION,
    ):
        Notificacion.objects.create(
            usuario=request.user,
            mensaje=str(mensaje),
            tipo=tipo,
        )
        limitar_historial(request.user)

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