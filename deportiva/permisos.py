def _usuario_puede_administrar_ligas(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "secretaria")


def _usuario_puede_consultar_competencias(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(
        perfil
        and perfil.rol in (
            "secretaria",
            "entrenador",
            "presidente",
        )
    )


def _usuario_puede_administrar_entrenamientos(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(
        perfil
        and perfil.rol in ("secretaria", "entrenador")
    )


def _usuario_puede_registrar_asistencia(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "entrenador")