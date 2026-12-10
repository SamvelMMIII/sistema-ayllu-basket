from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from cuentas import notificaciones as messages

from ..forms import ActualizarJugadorForm, ApoderadoForm, JugadorForm
from ..models import Apoderado, Categoria, Jugador
from ..permisos import (
    _usuario_puede_consultar_jugadores,
    _usuario_puede_gestionar,
)
from ..reglas import _categoria_por_nacimiento


@login_required(login_url="cuentas:login")
def jugadores(request):
    if not _usuario_puede_consultar_jugadores(request):
        return redirect("cuentas:sin_permiso")

    perfil = getattr(request.user, "perfil", None)
    es_entrenador = bool(perfil and perfil.rol == "entrenador")
    query = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "").strip()

    lista_jugadores = Jugador.objects.select_related("categoria").order_by(
        "nombre_completo"
    )
    if not es_entrenador:
        lista_jugadores = lista_jugadores.select_related("apoderado")
    if query:
        filtros = (
            Q(nombre_completo__icontains=query)
            | Q(rut_jugador__icontains=query)
            | Q(categoria__nombre_categoria__icontains=query)
        )
        if not es_entrenador:
            filtros |= (
                Q(apoderado__nombre_completo__icontains=query)
                | Q(apoderado__rut_apoderado__icontains=query)
            )
        lista_jugadores = lista_jugadores.filter(filtros)

    categoria_seleccionada = None
    if categoria_id.isdigit():
        categoria_seleccionada = int(categoria_id)
    elif categoria_id:
        categoria = (
            Categoria.objects.filter(nombre_categoria__iexact=categoria_id)
            .first()
        )
        categoria_seleccionada = categoria.pk if categoria else None
        categoria_id = str(categoria_seleccionada) if categoria else ""
    if categoria_seleccionada:
        lista_jugadores = lista_jugadores.filter(categoria_id=categoria_seleccionada)

    return render(request, "gestion/personas/jugadores.html", {
        "jugadores": lista_jugadores,
        "categorias": Categoria.objects.order_by("nombre_categoria"),
        "query": query,
        "categoria_id": categoria_id,
        "categoria_seleccionada": categoria_seleccionada,
        "total_jugadores": Jugador.objects.count(),
        "puede_gestionar": _usuario_puede_gestionar(request),
        "es_entrenador": es_entrenador,
    })


@login_required(login_url="cuentas:login")
def registrar_jugador(request):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = JugadorForm(request.POST)
        if form.is_valid():
            jugador = form.save(commit=False)
            categoria = _categoria_por_nacimiento(
                jugador.fecha_nacimiento,
                jugador.rama,
            )
            if categoria:
                jugador.categoria = categoria
                jugador.save()
                messages.success(request, "El jugador fue inscrito correctamente.")
                return redirect("gestion:jugadores")
            form.add_error(
                "fecha_nacimiento",
                "No hay una categoría configurada para el año de nacimiento ingresado.",
            )
    else:
        form = JugadorForm()
    return render(request, "gestion/personas/registrar_jugador.html", {"form": form})


@login_required(login_url="cuentas:login")
def editar_jugador(request, jugador_id):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    jugador = get_object_or_404(
        Jugador.objects.select_related("categoria", "apoderado"),
        pk=jugador_id,
    )
    if request.method == "POST":
        form = ActualizarJugadorForm(request.POST, instance=jugador)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f"Los datos de {jugador.nombre_completo} fueron actualizados.",
            )
            return redirect("gestion:jugadores")
    else:
        form = ActualizarJugadorForm(instance=jugador)

    return render(request, "gestion/personas/editar_jugador.html", {
        "form": form,
        "jugador": jugador,
    })


@login_required(login_url="cuentas:login")
def apoderados(request):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    lista = Apoderado.objects.all().order_by("nombre_completo")
    return render(request, "gestion/personas/apoderados.html", {"apoderados": lista})


@login_required(login_url="cuentas:login")
def registrar_apoderado(request):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = ApoderadoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "El apoderado fue registrado correctamente.")
            return redirect("gestion:apoderados")
    else:
        form = ApoderadoForm()
    return render(request, "gestion/personas/registrar_apoderado.html", {"form": form})


@login_required(login_url="cuentas:login")
def apoderado_detalle(request, apoderado_id):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")
    apoderado = get_object_or_404(Apoderado, pk=apoderado_id)
    jugadores_lista = (
        apoderado.jugador_set
        .select_related("categoria")
        .order_by("nombre_completo")
    )
    return render(request, "gestion/personas/apoderado_detalle.html", {
        "apoderado": apoderado,
        "jugadores": jugadores_lista,
        "total_jugadores": jugadores_lista.count(),
    })


@login_required(login_url="cuentas:login")
def editar_apoderado(request, apoderado_id):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")
    apoderado = get_object_or_404(Apoderado, pk=apoderado_id)
    if request.method == "POST":
        form = ApoderadoForm(request.POST, instance=apoderado)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f"El apoderado {apoderado.nombre_completo} fue actualizado.",
            )
            return redirect("gestion:apoderado_detalle", apoderado_id=apoderado.pk)
    else:
        form = ApoderadoForm(instance=apoderado)

    return render(request, "gestion/personas/registrar_apoderado.html", {"form": form})