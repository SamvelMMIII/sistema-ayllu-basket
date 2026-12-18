def usuario_puede_ver_pagos(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "tesorera")


def usuario_puede_ver_resumen_financiero(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol in ("tesorera", "presidente"))