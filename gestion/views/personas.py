from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from cuentas import notificaciones as messages
from cuentas.models import PerfilUsuario

from ..accesos import _crear_cuenta_de_acceso, _enviar_enlace_activacion
from ..forms import ActualizarJugadorForm, ApoderadoForm, JugadorForm
from ..models import Apoderado, Categoria, Jugador
from ..permisos import (
    _categorias_entrenador,
    _usuario_puede_consultar_jugadores,
    _usuario_puede_editar_datos_salud,
    _usuario_puede_gestionar,
    _usuario_puede_ver_datos_salud,
)
from ..reglas import _categoria_por_nacimiento, _es_menor_de_edad


@login_required(login_url="cuentas:login")
def jugadores(request):
    if not _usuario_puede_consultar_jugadores(request):
        return redirect("cuentas:sin_permiso")

    perfil = getattr(request.user, "perfil", None)
    es_entrenador = bool(
        not request.user.is_superuser
        and perfil
        and perfil.rol == "entrenador"
    )
    query = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "").strip()

    lista_jugadores = Jugador.objects.select_related("categoria").order_by(
        "nombre_completo"
    )
    categorias_visibles = Categoria.objects.order_by("nombre_categoria")
    if es_entrenador:
        categorias_visibles = _categorias_entrenador(request)
        lista_jugadores = lista_jugadores.filter(
            categoria__in=categorias_visibles
        )
    if not es_entrenador:
        lista_jugadores = lista_jugadores.select_related(
            "apoderado",
            "perfil_usuario__usuario",
        )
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
        "categorias": categorias_visibles,
        "query": query,
        "categoria_id": categoria_id,
        "categoria_seleccionada": categoria_seleccionada,
        "total_jugadores": lista_jugadores.count(),
        "puede_gestionar": _usuario_puede_gestionar(request),
        "es_entrenador": es_entrenador,
        "puede_ver_datos_salud": _usuario_puede_ver_datos_salud(request),
        "columnas_jugadores": (
            3
            + int(es_entrenador)
            + (4 if _usuario_puede_gestionar(request) else 0)
            + int(_usuario_puede_ver_datos_salud(request))
        ),
    })


@login_required(login_url="cuentas:login")
def registrar_jugador(request):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    if request.method == "POST":
        form = JugadorForm(request.POST)
        if not _usuario_puede_editar_datos_salud(request):
            for campo in (
                "tiene_condicion_salud",
                "detalle_salud",
                "contacto_emergencia_nombre",
                "contacto_emergencia_telefono",
                "autoriza_uso_datos_salud",
            ):
                form.fields.pop(campo, None)
        if form.is_valid():
            jugador = form.save(commit=False)
            categoria = _categoria_por_nacimiento(
                jugador.fecha_nacimiento,
                jugador.rama,
            )
            if categoria:
                jugador.categoria = categoria
                try:
                    with transaction.atomic():
                        jugador.save()
                        if _es_menor_de_edad(jugador.fecha_nacimiento):
                            apoderado = jugador.apoderado
                            perfil, enviar_activacion = _crear_cuenta_de_acceso(
                                apoderado.rut_apoderado,
                                apoderado.correo,
                                apoderado.nombre_completo,
                                PerfilUsuario.Rol.APODERADO,
                                apoderado=apoderado,
                            )
                        else:
                            perfil, enviar_activacion = _crear_cuenta_de_acceso(
                                jugador.rut_jugador,
                                jugador.correo_contacto,
                                jugador.nombre_completo,
                                PerfilUsuario.Rol.JUGADOR,
                                jugador=jugador,
                            )
                except IntegrityError:
                    form.add_error(
                        None,
                        "No se pudo crear el acceso. Revisa si el RUT ya tiene otra cuenta vinculada.",
                    )
                else:
                    messages.success(request, "El jugador fue inscrito correctamente.")
                    if enviar_activacion:
                        if _enviar_enlace_activacion(request, perfil.usuario):
                            messages.success(
                                request,
                                "Enviamos un enlace para crear la contraseña de acceso.",
                            )
                        else:
                            messages.warning(
                                request,
                                "La cuenta quedó creada, pero no se pudo enviar el enlace. Contacta al club para activarla.",
                            )
                    else:
                        messages.info(
                            request,
                            "La cuenta ya estaba vinculada y conserva su contraseña actual.",
                        )
                    return redirect("gestion:jugadores")
            else:
                form.add_error(
                    "fecha_nacimiento",
                    "No hay una categoría configurada para el año de nacimiento ingresado.",
                )
    else:
        form = JugadorForm()
        if not _usuario_puede_editar_datos_salud(request):
            for campo in (
                "tiene_condicion_salud",
                "detalle_salud",
                "contacto_emergencia_nombre",
                "contacto_emergencia_telefono",
                "autoriza_uso_datos_salud",
            ):
                form.fields.pop(campo, None)
    return render(request, "gestion/personas/registrar_jugador.html", {
        "form": form,
        "puede_editar_datos_salud": _usuario_puede_editar_datos_salud(request),
    })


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
        if not _usuario_puede_editar_datos_salud(request):
            for campo in (
                "tiene_condicion_salud",
                "detalle_salud",
                "contacto_emergencia_nombre",
                "contacto_emergencia_telefono",
                "autoriza_uso_datos_salud",
            ):
                form.fields.pop(campo, None)
        if form.is_valid():
            jugador = form.save()
            if jugador.apoderado and form.cleaned_data["correo_contacto"]:
                apoderado = jugador.apoderado
                apoderado.correo = form.cleaned_data["correo_contacto"]
                apoderado.save(update_fields=["correo"])
                perfil_apoderado = getattr(apoderado, "perfil_usuario", None)
                if perfil_apoderado:
                    usuario = perfil_apoderado.usuario
                    usuario.email = apoderado.correo
                    usuario.save(update_fields=["email"])
            elif jugador.correo_contacto and hasattr(jugador, "perfil_usuario"):
                usuario = jugador.perfil_usuario.usuario
                usuario.email = jugador.correo_contacto
                usuario.save(update_fields=["email"])
            messages.success(
                request,
                f"Los datos de {jugador.nombre_completo} fueron actualizados.",
            )
            return redirect("gestion:jugadores")
    else:
        form = ActualizarJugadorForm(instance=jugador)
        if not _usuario_puede_editar_datos_salud(request):
            for campo in (
                "tiene_condicion_salud",
                "detalle_salud",
                "contacto_emergencia_nombre",
                "contacto_emergencia_telefono",
                "autoriza_uso_datos_salud",
            ):
                form.fields.pop(campo, None)

    return render(request, "gestion/personas/editar_jugador.html", {
        "form": form,
        "jugador": jugador,
        "puede_editar_datos_salud": _usuario_puede_editar_datos_salud(request),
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