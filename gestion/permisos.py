from .models import Categoria


def _usuario_puede_gestionar(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol in ("tesorera", "secretaria"))


def _usuario_puede_consultar_jugadores(request):
    if _usuario_puede_gestionar(request):
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol in ("entrenador", "presidente"))


def _categorias_entrenador(request):
    perfil = getattr(request.user, "perfil", None)
    if not perfil or perfil.rol != "entrenador":
        return Categoria.objects.none()
    return Categoria.objects.filter(entrenadores=perfil).distinct()


def _usuario_puede_ver_datos_salud(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(
        perfil
        and perfil.rol in ("secretaria", "presidente", "entrenador")
    )


def _usuario_puede_editar_datos_salud(request):
    if request.user.is_superuser:
        return True
    perfil = getattr(request.user, "perfil", None)
    return bool(perfil and perfil.rol == "secretaria")