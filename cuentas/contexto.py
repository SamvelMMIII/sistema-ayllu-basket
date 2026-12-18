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
        "notificaciones_recientes": (
            Notificacion.objects
            .filter(usuario=usuario)
            .order_by("-fecha_creacion", "-pk")[:20]
            if usuario.is_authenticated
            else []
        ),
        "puede_gestionar_usuarios": bool(
            usuario.is_authenticated and usuario.is_superuser
        ),
        "puede_ver_mi_cuenta": bool(
            usuario.is_authenticated
            and perfil
            and perfil.rol in ("jugador", "apoderado")
        ),
        "puede_ver_competencias": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (
                    perfil and perfil.rol in (
                        "secretaria",
                        "entrenador",
                        "presidente",
                    )
                )
            )
        ),
        "puede_ver_calendario": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (
                    perfil
                    and perfil.rol in (
                        "secretaria",
                        "entrenador",
                        "presidente",
                        "jugador",
                        "apoderado",
                    )
                )
            )
        ),
        "puede_ver_pagos": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (perfil and perfil.rol == "tesorera")
            )
        ),
        "puede_ver_resumen_financiero": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (perfil and perfil.rol in ("tesorera", "presidente"))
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
                        "entrenador",
                        "presidente",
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
                    and perfil.rol in (
                        "tesorera",
                        "secretaria",
                        "entrenador",
                        "presidente",
                    )
                )
            )
        ),
        "puede_revisar_solicitudes": puede_revisar_solicitudes,
        "puede_gestionar_historia": bool(
            usuario.is_authenticated
            and (
                usuario.is_superuser
                or (perfil and perfil.rol in ("presidente", "secretaria"))
            )
        ),
    }