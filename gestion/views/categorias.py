from django.contrib.auth.decorators import login_required
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cuentas import notificaciones as messages

from ..forms import AsignarEntrenadorForm, CategoriaForm
from ..models import RAMA_CHOICES, Categoria, Jugador
from ..permisos import (
    _categorias_entrenador,
    _usuario_puede_consultar_jugadores,
    _usuario_puede_gestionar,
    _usuario_puede_ver_datos_salud,
)


@login_required(login_url="cuentas:login")
def categorias(request):
    temporada = timezone.localdate().year
    perfil = getattr(request.user, "perfil", None)
    es_cuenta_familiar = bool(
        perfil and perfil.rol in ("jugador", "apoderado")
    )
    jugadores_vinculados = Jugador.objects.none()

    if perfil and perfil.rol == "jugador" and perfil.jugador_id:
        jugadores_vinculados = Jugador.objects.filter(pk=perfil.jugador_id)
    elif perfil and perfil.rol == "apoderado" and perfil.apoderado_id:
        jugadores_vinculados = Jugador.objects.filter(
            apoderado_id=perfil.apoderado_id
        )

    categorias = Categoria.objects.all()
    if es_cuenta_familiar:
        categorias = categorias.filter(
            pk__in=jugadores_vinculados.values("categoria_id")
        )
    elif not request.user.is_superuser and perfil and perfil.rol == "entrenador":
        categorias = _categorias_entrenador(request)

    categorias_club = sorted(
        categorias,
        key=lambda categoria: (
            categoria.edad_minima,
            categoria.edad_maxima is None,
            categoria.edad_maxima or 0,
            categoria.nombre_categoria,
        ),
    )
    jugadores_por_categoria = {}
    if es_cuenta_familiar:
        for jugador in jugadores_vinculados.select_related("categoria"):
            jugadores_por_categoria.setdefault(jugador.categoria_id, []).append(
                jugador.nombre_completo
            )
        for categoria in categorias_club:
            categoria.jugadores_del_usuario = jugadores_por_categoria.get(
                categoria.pk,
                [],
            )

    grupos_categorias = []
    for rama, nombre in RAMA_CHOICES:
        categorias_rama = [
            categoria
            for categoria in categorias_club
            if categoria.rama == rama
        ]
        if categorias_rama:
            grupos_categorias.append(
                {
                    "rama": rama,
                    "nombre": "Mixtas" if rama == "mixta" else nombre,
                    "categorias": categorias_rama,
                }
            )

    return render(
        request,
        "gestion/categoria/categorias.html",
        {
            "categorias": categorias_club,
            "grupos_categorias": grupos_categorias,
            "temporada": temporada,
            "total_categorias": len(categorias_club),
            "total_jugadores": (
                Jugador.objects.filter(categoria__in=categorias_club).count()
                if perfil and perfil.rol == "entrenador"
                else Jugador.objects.count()
            ),
            "puede_gestionar": _usuario_puede_gestionar(request),
            "puede_consultar_jugadores": _usuario_puede_consultar_jugadores(request),
            "puede_ver_detalle_categoria": (
                _usuario_puede_consultar_jugadores(request)
                or es_cuenta_familiar
            ),
            "es_entrenador": bool(
                not request.user.is_superuser
                and perfil
                and perfil.rol == "entrenador"
            ),
            "es_cuenta_familiar": es_cuenta_familiar,
            "es_jugador": bool(perfil and perfil.rol == "jugador"),
        },
    )


@login_required(login_url="cuentas:login")
def asignar_entrenador(request):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = AsignarEntrenadorForm(request.POST)
        if form.is_valid():
            entrenador = form.cleaned_data["entrenador"]
            if form.cleaned_data["todas_las_categorias"]:
                categorias_asignadas = list(Categoria.objects.all())
            else:
                categorias_asignadas = list(form.cleaned_data["categorias"])

            if not categorias_asignadas:
                messages.error(request, "No hay categorías para asignar.")
            else:
                entrenador.categorias_a_cargo.add(*categorias_asignadas)
                nombre = (
                    entrenador.usuario.get_full_name()
                    or entrenador.usuario.email
                )
                messages.success(
                    request,
                    f"Se guardó la asignación de {nombre} en "
                    f"{len(categorias_asignadas)} categorías.",
                )
                return redirect("gestion:categorias")
    else:
        form = AsignarEntrenadorForm()

    return render(
        request,
        "gestion/categoria/asignar_entrenador.html",
        {"form": form},
    )


@login_required(login_url="cuentas:login")
def crear_categoria(request):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")
    if request.method == "POST":
        form = CategoriaForm(request.POST)
        if form.is_valid():
            categoria = form.save()
            messages.success(
                request,
                f"La categoría {categoria.nombre_categoria} fue creada.",
            )
            return redirect("gestion:categorias")
    else:
        form = CategoriaForm()
    return render(request, "gestion/categoria/categoria_form.html", {"form": form})


@login_required(login_url="cuentas:login")
def editar_categoria(request, categoria_id):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")
    categoria = get_object_or_404(Categoria, pk=categoria_id)
    if request.method == "POST":
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f"La categoría {categoria.nombre_categoria} fue actualizada.",
            )
            return redirect("gestion:categoria_detalle", categoria_id=categoria.pk)
    else:
        form = CategoriaForm(instance=categoria)

    return render(request, "gestion/categoria/categoria_form.html", {"form": form})


@login_required(login_url="cuentas:login")
def categoria_detalle(request, categoria_id):
    perfil = getattr(request.user, "perfil", None)
    es_cuenta_familiar = bool(
        perfil and perfil.rol in ("jugador", "apoderado")
    )
    puede_consultar_todas = _usuario_puede_consultar_jugadores(request)

    if not puede_consultar_todas and not es_cuenta_familiar:
        return redirect("cuentas:sin_permiso")

    categoria = get_object_or_404(Categoria, pk=categoria_id)
    if (
        not request.user.is_superuser
        and perfil
        and perfil.rol == "entrenador"
        and not categoria.entrenadores.filter(pk=perfil.pk).exists()
    ):
        return redirect("cuentas:sin_permiso")
    jugadores_lista = categoria.jugador_set.order_by("nombre_completo")
    if es_cuenta_familiar:
        if perfil.rol == "jugador" and perfil.jugador_id:
            jugadores_lista = jugadores_lista.filter(pk=perfil.jugador_id)
        elif perfil.rol == "apoderado" and perfil.apoderado_id:
            jugadores_lista = jugadores_lista.filter(
                apoderado_id=perfil.apoderado_id
            )
        else:
            jugadores_lista = jugadores_lista.none()

        if not jugadores_lista.exists():
            return redirect("cuentas:sin_permiso")

    puede_gestionar = _usuario_puede_gestionar(request)
    es_entrenador = bool(
        not request.user.is_superuser
        and perfil
        and perfil.rol == "entrenador"
    )
    if puede_gestionar:
        jugadores_lista = jugadores_lista.select_related("apoderado")
    elif es_entrenador or es_cuenta_familiar:
        jugadores_lista = jugadores_lista.only(
            "nombre_completo",
            "rut_jugador",
            "fecha_nacimiento",
            "tiene_condicion_salud",
            "detalle_salud",
            "contacto_emergencia_nombre",
            "contacto_emergencia_telefono",
        )

    total_jugadores = jugadores_lista.count()
    return render(request, "gestion/categoria/categoria_detalle.html", {
        "categoria": categoria,
        "jugadores": jugadores_lista,
        "total_jugadores": total_jugadores,
        "temporada": timezone.localdate().year,
        "puede_gestionar": puede_gestionar,
        "es_entrenador": es_entrenador,
        "puede_ver_datos_salud": _usuario_puede_ver_datos_salud(request),
        "es_cuenta_familiar": es_cuenta_familiar,
        "es_jugador": bool(perfil and perfil.rol == "jugador"),
    })


@login_required(login_url="cuentas:login")
@require_POST
def eliminar_categoria(request, categoria_id):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    categoria = get_object_or_404(Categoria, pk=categoria_id)
    if categoria.jugador_set.exists() or categoria.partidos.exists():
        messages.error(
            request,
            "No se puede eliminar porque tiene jugadores o partidos asociados.",
        )
        return redirect("gestion:categoria_detalle", categoria_id=categoria.pk)

    nombre_categoria = categoria.nombre_categoria
    try:
        categoria.delete()
    except ProtectedError:
        messages.error(
            request,
            "No se puede eliminar porque tiene jugadores o partidos asociados.",
        )
        return redirect("gestion:categoria_detalle", categoria_id=categoria.pk)

    messages.success(request, f"La categoría {nombre_categoria} fue eliminada.")
    return redirect("gestion:categorias")