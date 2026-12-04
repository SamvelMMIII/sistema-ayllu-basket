from .models import Notificacion


def contexto_cuenta(request):
    usuario = request.user
    perfil = getattr(usuario, "perfil", None) if usuario.is_authenticated else None
    roles = {"tesorera", "secretaria"}
    puede_revisar_solicitudes = bool(
        usuario.is_authenticated
        and (
            usuario.is_superuser
            or (perfil and perfil.rol == "secretaria")
        )
    )
    return {
        "perfil_actual": perfil,
        "notificaciones_no_leidas": (
            Notificacion.objects
            .filter(usuario=usuario, leida=False)
            .count()
            if usuario.is_authenticated
            else 0
        ),
        "puede_gestionar_usuarios": bool(
            usuario.is_authenticated and usuario.is_superuser
        ),
        "puede_ver_pagos": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (perfil and perfil.rol == "tesorera")
            )
        ),
        "puede_ver_entrenamientos": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (
                    perfil
                    and perfil.rol in (
                        "secretaria",
                        "tesorera",
                        "entrenador",
                    )
                )
            )
        ),
        "puede_gestionar_jugadores": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (perfil and perfil.rol in roles)
            )
        ),
        "puede_consultar_jugadores": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (
                    perfil
                    and perfil.rol in ("tesorera", "secretaria", "entrenador")
                )
            )
        ),
        "puede_revisar_solicitudes": puede_revisar_solicitudes,
    }