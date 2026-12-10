def _usuario_puede_gestionar(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol in ("tesorera", "secretaria"))


def _usuario_puede_ver_pagos(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "tesorera")


def _usuario_puede_consultar_jugadores(request):
    if _usuario_puede_gestionar(request):
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol in ("entrenador", "presidente"))