from django.conf import settings
from cuentas import notificaciones as messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum, Count
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.encoding import force_bytes
from django.utils.html import strip_tags
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.http import require_POST

from cuentas.models import PerfilUsuario

from .forms import (
    ActualizarJugadorForm,
    ApoderadoForm,
    JugadorForm,
    RechazoSolicitudForm,
    SolicitudInscripcionForm,
    CategoriaForm,
)

from .models import (
    RAMA_CHOICES,
    RAMA_PERSONA_CHOICES,
    Apoderado,
    Categoria,
    Jugador,
    SolicitudInscripcion,
    Mensualidad,
)
from .validaciones import calcular_edad


def _es_menor_de_edad(fecha_nacimiento):
    return calcular_edad(fecha_nacimiento) < 18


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
    return bool(perfil and perfil.rol == "entrenador")


def _categoria_por_nacimiento(fecha_nacimiento, rama, temporada=None):
    if temporada is None:
        temporada = timezone.localdate().year

    edad_en_temporada = temporada - fecha_nacimiento.year
    categorias = Categoria.objects.filter(
        edad_minima__lte=edad_en_temporada,
        rama__in=(rama, "mixta"),
    ).filter(
        Q(edad_maxima__gte=edad_en_temporada) | Q(edad_maxima__isnull=True)
    )

    categoria_por_edad = categorias.filter(
        edad_maxima__isnull=False,
    ).order_by("-edad_minima", "edad_maxima", "nombre_categoria").first()
    if categoria_por_edad:
        return categoria_por_edad

    return categorias.filter(
        edad_maxima__isnull=True,
    ).order_by("-edad_minima", "nombre_categoria").first()


def _crear_cuenta_de_acceso(rut, correo, nombre, rol, jugador=None, apoderado=None):
    perfil_rut = PerfilUsuario.objects.select_related("usuario").filter(
        rut=rut,
    ).first()
    if jugador:
        perfil_persona = PerfilUsuario.objects.select_related("usuario").filter(
            jugador=jugador,
        ).first()
    else:
        perfil_persona = PerfilUsuario.objects.select_related("usuario").filter(
            apoderado=apoderado,
        ).first()

    if perfil_rut and perfil_persona and perfil_rut.pk != perfil_persona.pk:
        raise IntegrityError("El RUT ya esta vinculado a otra cuenta.")

    perfil = perfil_rut or perfil_persona
    if perfil:
        if perfil.rol != rol:
            raise IntegrityError("El RUT ya tiene otro rol de acceso.")
        if perfil.jugador_id not in (None, jugador.pk if jugador else None):
            raise IntegrityError("El jugador ya esta vinculado a otra cuenta.")
        if perfil.apoderado_id not in (None, apoderado.pk if apoderado else None):
            raise IntegrityError("El apoderado ya esta vinculado a otra cuenta.")

        perfil.rut = rut
        perfil.jugador = jugador
        perfil.apoderado = apoderado
        if apoderado:
            perfil.telefono = apoderado.telefono
        elif jugador:
            perfil.telefono = jugador.telefono
        perfil.save(update_fields=["rut", "jugador", "apoderado", "telefono"])

        usuario = perfil.usuario
        if not usuario.has_usable_password():
            usuario.set_password(get_random_string(50))
            usuario.save(update_fields=["password"])
            return perfil, True
        return perfil, False

    User = get_user_model()
    usuario = User.objects.filter(username=rut).first()
    if usuario:
        perfil_existente = PerfilUsuario.objects.filter(usuario=usuario).exists()
        if usuario.is_staff or perfil_existente:
            raise IntegrityError("El RUT ya esta asociado a una cuenta del club.")
        if usuario.email and usuario.email.casefold() != correo.casefold():
            raise IntegrityError("El RUT ya esta asociado a otro correo.")
        if not usuario.email:
            usuario.email = correo
        enviar_activacion = not usuario.has_usable_password()
        if enviar_activacion:
            usuario.set_password(get_random_string(50))
            usuario.save(update_fields=["email", "password"])
        else:
            usuario.save(update_fields=["email"])
    else:
        partes_nombre = nombre.strip().split(maxsplit=1)
        usuario = User(
            username=rut,
            email=correo,
            first_name=partes_nombre[0][:30] if partes_nombre else "",
            last_name=partes_nombre[1][:150] if len(partes_nombre) > 1 else "",
        )
        usuario.set_password(get_random_string(50))
        usuario.save()
        enviar_activacion = True

    perfil = PerfilUsuario.objects.create(
        usuario=usuario,
        rut=rut,
        rol=rol,
        jugador=jugador,
        apoderado=apoderado,
        telefono=(
            apoderado.telefono
            if apoderado
            else jugador.telefono if jugador else ""
        ),
    )
    return perfil, enviar_activacion


def _enviar_enlace_activacion(request, usuario):
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    ruta = reverse(
        "cuentas:password_reset_confirm",
        kwargs={"uidb64": uid, "token": token},
    )
    enlace = request.build_absolute_uri(ruta)
    contenido_html = render_to_string(
        "cuentas/activar_cuenta.html",
        {
            "nombre": usuario.get_full_name() or usuario.email,
            "enlace": enlace,
        },
    )
    return bool(
        send_mail(
            "Activa tu cuenta de Ayllu Basket",
            strip_tags(contenido_html),
            settings.DEFAULT_FROM_EMAIL,
            [usuario.email],
            fail_silently=True,
            html_message=contenido_html,
        )
    )

def _notificar_revision(request, solicitud, asunto, mensaje):
    enviado = send_mail(
        asunto,
        mensaje,
        settings.DEFAULT_FROM_EMAIL,
        [solicitud.correo_contacto],
        fail_silently=True,
    )
    if not enviado:
        messages.warning(
            request,
            "La decisión quedó guardada, pero no se pudo enviar el correo.",
        )


def _mostrar_revision(request, solicitud, form_rechazo):
    return render(
        request,
        "gestion/revisar_solicitud.html",
        {
            "solicitud": solicitud,
            "form_rechazo": form_rechazo,
            "es_menor": _es_menor_de_edad(solicitud.fecha_nacimiento),
        },
    )


@login_required(login_url="cuentas:login")
def solicitudes_inscripcion(request):
    if not request.user.is_superuser:
        perfil = getattr(request.user, "perfil", None)
        if not perfil or perfil.rol != "secretaria":
            return redirect("cuentas:sin_permiso")

    solicitudes = SolicitudInscripcion.objects.filter(
        estado=SolicitudInscripcion.Estado.PENDIENTE
    )
    return render(
        request,
        "gestion/solicitudes_inscripcion.html",
        {"solicitudes": solicitudes},
    )


@login_required(login_url="cuentas:login")
def revisar_solicitud(request, solicitud_id):
    if not request.user.is_superuser:
        perfil = getattr(request.user, "perfil", None)
        if not perfil or perfil.rol != "secretaria":
            return redirect("cuentas:sin_permiso")

    solicitud = get_object_or_404(SolicitudInscripcion, pk=solicitud_id)
    return _mostrar_revision(
        request,
        solicitud,
        RechazoSolicitudForm(),
    )


@login_required(login_url="cuentas:login")
@require_POST
def aprobar_solicitud(request, solicitud_id):
    if not request.user.is_superuser:
        perfil = getattr(request.user, "perfil", None)
        if not perfil or perfil.rol != "secretaria":
            return redirect("cuentas:sin_permiso")

    perfil_acceso = None
    enviar_activacion = False
    try:
        with transaction.atomic():
            solicitud = get_object_or_404(
                SolicitudInscripcion.objects.select_for_update(),
                pk=solicitud_id,
            )
            if solicitud.estado != SolicitudInscripcion.Estado.PENDIENTE:
                messages.warning(
                    request,
                    "Esta solicitud ya fue revisada.",
                )
                return redirect("gestion:solicitudes_inscripcion")

            jugador_existente = Jugador.objects.filter(
                rut_jugador=solicitud.rut_jugador,
            ).first()
            if jugador_existente:
                messages.error(
                    request,
                    "Ya existe un jugador registrado con ese RUT.",
                )
                return redirect(
                    "gestion:revisar_solicitud",
                    solicitud_id=solicitud.pk,
                )

            rama = solicitud.rama or request.POST.get("rama", "")
            ramas_validas = dict(RAMA_PERSONA_CHOICES)
            if rama not in ramas_validas:
                messages.error(
                    request,
                    "Selecciona Damas o Varones antes de aprobar la solicitud.",
                )
                return redirect(
                    "gestion:revisar_solicitud",
                    solicitud_id=solicitud.pk,
                )

            categoria = _categoria_por_nacimiento(
                solicitud.fecha_nacimiento,
                rama,
            )
            if not categoria:
                messages.error(
                    request,
                    "No hay una categoría configurada para el año de nacimiento.",
                )
                return redirect(
                    "gestion:revisar_solicitud",
                    solicitud_id=solicitud.pk,
                )

            apoderado = None
            if _es_menor_de_edad(solicitud.fecha_nacimiento):
                if not all(
                    (
                        solicitud.nombre_apoderado,
                        solicitud.rut_apoderado,
                        solicitud.telefono_apoderado,
                    )
                ):
                    messages.error(
                        request,
                        "La solicitud no contiene todos los datos del apoderado.",
                    )
                    return redirect(
                        "gestion:revisar_solicitud",
                        solicitud_id=solicitud.pk,
                    )

                apoderado = Apoderado.objects.filter(
                    rut_apoderado=solicitud.rut_apoderado,
                ).first()
                if not apoderado:
                    apoderado = Apoderado.objects.create(
                        nombre_completo=solicitud.nombre_apoderado,
                        rut_apoderado=solicitud.rut_apoderado,
                        telefono=solicitud.telefono_apoderado,
                        correo=solicitud.correo_contacto,
                    )

            jugador = Jugador.objects.create(
                nombre_completo=solicitud.nombre_jugador,
                rut_jugador=solicitud.rut_jugador,
                rama=rama,
                fecha_nacimiento=solicitud.fecha_nacimiento,
                categoria=categoria,
                apoderado=apoderado,
                telefono=solicitud.telefono_jugador,
            )
            if apoderado:
                perfil_acceso, enviar_activacion = _crear_cuenta_de_acceso(
                    apoderado.rut_apoderado,
                    apoderado.correo,
                    apoderado.nombre_completo,
                    PerfilUsuario.Rol.APODERADO,
                    apoderado=apoderado,
                )
            else:
                perfil_acceso, enviar_activacion = _crear_cuenta_de_acceso(
                    jugador.rut_jugador,
                    solicitud.correo_contacto,
                    jugador.nombre_completo,
                    PerfilUsuario.Rol.JUGADOR,
                    jugador=jugador,
                )
            solicitud.estado = SolicitudInscripcion.Estado.APROBADA
            solicitud.rama = rama
            solicitud.revisado_por = request.user
            solicitud.fecha_revision = timezone.now()
            solicitud.save(
                update_fields=[
                    "estado",
                    "rama",
                    "revisado_por",
                    "fecha_revision",
                ]
            )
    except IntegrityError:
        messages.error(
            request,
            (
                "No se pudo aprobar la solicitud porque ya existe un "
                "registro con esos datos."
            ),
        )
        return redirect(
            "gestion:revisar_solicitud",
            solicitud_id=solicitud_id,
        )

    messages.success(
        request,
        "La solicitud fue aprobada y el jugador quedó registrado.",
    )
    if enviar_activacion:
        if _enviar_enlace_activacion(request, perfil_acceso.usuario):
            messages.success(
                request,
                "Enviamos un enlace para crear la contraseña de acceso.",
            )
        else:
            messages.warning(
                request,
                "La cuenta quedó creada, pero no se pudo enviar el enlace. "
                "Contacta al club para activarla.",
            )
    else:
        _notificar_revision(
            request,
            solicitud,
            "Solicitud de inscripción aprobada",
            (
                f"La solicitud de inscripción de {solicitud.nombre_jugador} "
                "fue aprobada. La cuenta ya puede seguir utilizándose."
            ),
        )
    return redirect("gestion:solicitudes_inscripcion")


@login_required(login_url="cuentas:login")
@require_POST
def rechazar_solicitud(request, solicitud_id):
    if not request.user.is_superuser:
        perfil = getattr(request.user, "perfil", None)
        if not perfil or perfil.rol != "secretaria":
            return redirect("cuentas:sin_permiso")

    solicitud = get_object_or_404(SolicitudInscripcion, pk=solicitud_id)
    if solicitud.estado != SolicitudInscripcion.Estado.PENDIENTE:
        messages.warning(request, "Esta solicitud ya fue revisada.")
        return redirect("gestion:solicitudes_inscripcion")

    form = RechazoSolicitudForm(request.POST)
    if not form.is_valid():
        return _mostrar_revision(request, solicitud, form)

    solicitud.estado = SolicitudInscripcion.Estado.RECHAZADA
    solicitud.motivo_rechazo = form.cleaned_data["motivo_rechazo"]
    solicitud.revisado_por = request.user
    solicitud.fecha_revision = timezone.now()
    solicitud.save(
        update_fields=[
            "estado",
            "motivo_rechazo",
            "revisado_por",
            "fecha_revision",
        ]
    )

    messages.success(request, "La solicitud fue rechazada.")
    _notificar_revision(
        request,
        solicitud,
        "Solicitud de inscripción rechazada",
        (
            f"La solicitud de inscripción de {solicitud.nombre_jugador} "
            "fue rechazada por el siguiente motivo:\n\n"
            f"{solicitud.motivo_rechazo}"
        ),
    )
    return redirect("gestion:solicitudes_inscripcion")


def inicio_publico(request):
    return render(request, "gestion/inicio_publico.html")


def categorias_publicas(request):
    categorias = list(
        Categoria.objects.order_by(
            "edad_minima",
            "nombre_categoria",
        )
    )
    grupos_categorias = []
    for rama, nombre in RAMA_CHOICES:
        categorias_rama = [
            categoria
            for categoria in categorias
            if categoria.rama == rama
        ]
        if categorias_rama:
            grupos_categorias.append(
                {
                    "nombre": "Mixtas" if rama == "mixta" else nombre,
                    "categorias": categorias_rama,
                }
            )

    return render(
        request,
        "gestion/categorias_publicas.html",
        {
            "grupos_categorias": grupos_categorias,
            "temporada": timezone.localdate().year,
        },
    )


def solicitar_inscripcion(request):
    form = SolicitudInscripcionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "La solicitud fue enviada y quedó pendiente de revisión.",
        )
        return redirect("gestion:solicitar_inscripcion")

    return render(
        request,
        "gestion/solicitar_inscripcion.html",
        {"form": form},
    )


@login_required(login_url="cuentas:login")
def jugadores(request):
    if not _usuario_puede_consultar_jugadores(request):
        return redirect("cuentas:sin_permiso")

    perfil = getattr(request.user, "perfil", None)
    es_entrenador = bool(perfil and perfil.rol == "entrenador")
    query = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "").strip()

    lista_jugadores = (
        Jugador.objects.select_related("categoria", "apoderado")
        .order_by("nombre_completo")
    )
    if query:
        filtros = (
            Q(nombre_completo__icontains=query)
            | Q(categoria__nombre_categoria__icontains=query)
        )
        if not es_entrenador:
            filtros |= (
                Q(rut_jugador__icontains=query)
                | Q(apoderado__nombre_completo__icontains=query)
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

    return render(request, "gestion/jugadores.html", {
        "jugadores": lista_jugadores,
        "categorias": Categoria.objects.order_by("nombre_categoria"),
        "query": query,
        "categoria_id": categoria_id,
        "categoria_seleccionada": categoria_seleccionada,
        "total_jugadores": Jugador.objects.count(),
        "puede_gestionar": _usuario_puede_gestionar(request),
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
    return render(request, "gestion/registrar_jugador.html", {"form": form})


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

    return render(request, "gestion/editar_jugador.html", {
        "form": form,
        "jugador": jugador,
    })


@login_required(login_url="cuentas:login")
def apoderados(request):
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    lista = Apoderado.objects.all().order_by("nombre_completo")
    return render(request, "gestion/apoderados.html", {"apoderados": lista})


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
    return render(request, "gestion/registrar_apoderado.html", {"form": form})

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
    return render(request, "gestion/apoderado_detalle.html", {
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

    return render(request, "gestion/registrar_apoderado.html", {"form": form})


@login_required(login_url="cuentas:login")
def home(request):
    return render(
        request,
        "gestion/home.html",
        {
            "total_jugadores": Jugador.objects.count(),
            "total_categorias": Categoria.objects.count(),
            "total_apoderados": Apoderado.objects.count(),
        },
    )


@login_required(login_url="cuentas:login")
def categorias(request):
    temporada = timezone.localdate().year
    categorias_club = sorted(
        Categoria.objects.all(),
        key=lambda categoria: (
            categoria.edad_minima,
            categoria.edad_maxima is None,
            categoria.edad_maxima or 0,
            categoria.nombre_categoria,
        ),
    )
    return render(
        request,
        "gestion/categoria/categorias.html",
        {
            "categorias": categorias_club,
            "temporada": temporada,
            "total_categorias": len(categorias_club),
            "total_jugadores": Jugador.objects.count(),
            "puede_gestionar": _usuario_puede_gestionar(request),
        },
    )


@login_required(login_url="cuentas:login")
def calendario(request):
    return render(request, "gestion/calendario.html")


@login_required(login_url="cuentas:login")
def pagos(request):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")
    return render(request, "gestion/pagos.html")


@login_required(login_url="cuentas:login")
def usuarios(request):
    if not request.user.is_superuser:
        return redirect("cuentas:sin_permiso")
    return redirect("admin:cuentas_perfilusuario_changelist")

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
    if not _usuario_puede_gestionar(request):
        return redirect("cuentas:sin_permiso")

    categoria = get_object_or_404(Categoria, pk=categoria_id)
    jugadores_lista = (
        categoria.jugador_set
        .select_related("apoderado")
        .order_by("nombre_completo")
    )
    return render(request, "gestion/categoria/categoria_detalle.html", {
        "categoria": categoria,
        "jugadores": jugadores_lista,
        "total_jugadores": jugadores_lista.count(),
        "temporada": timezone.localdate().year,
        "puede_gestionar": _usuario_puede_gestionar(request),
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


@login_required(login_url="cuentas:login")
def pagos(request):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")
    
    ahora = timezone.localtime()
    mes_actual = ahora.month
    anio_actual = ahora.year
    
    jugadores = Jugador.objects.select_related('categoria').all()
    creadas = 0
    
    for jugador in jugadores:
        precio = jugador.categoria.precio_mensualidad if jugador.categoria else None
        mensualidad, created = Mensualidad.objects.get_or_create(
            jugador=jugador,
            mes=mes_actual,
            anio=anio_actual,
            defaults={'monto': precio}
        )
        if created:
            creadas += 1

    if creadas > 0:
        messages.info(request, f"El sistema generó automáticamente {creadas} cuotas para el mes {mes_actual}/{anio_actual}.")

    query = request.GET.get("q", "").strip()
    
    categoria_id = request.GET.get("categoria", "").strip() 
    
    mensualidades = Mensualidad.objects.select_related('jugador').all()
    
    if query:
        mensualidades = mensualidades.filter(
            Q(jugador__nombre_completo__icontains=query) | 
            Q(jugador__rut_jugador__icontains=query)
        )
        
    if categoria_id:
        mensualidades = mensualidades.filter(jugador__categoria_id=categoria_id)

    pendientes = mensualidades.filter(esta_pagada=False).count()
    pagadas = mensualidades.filter(esta_pagada=True).count()
    
    return render(request, "gestion/pagos/pagos.html", {
        "mensualidades": mensualidades,
        "pendientes": pendientes,
        "pagadas": pagadas,
        "query": query,
        "categorias": Categoria.objects.order_by("nombre_categoria"), 
        "categoria_id": categoria_id,
    })

@login_required(login_url="cuentas:login")
def registrar_pago(request, mensualidad_id):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    mensualidad = get_object_or_404(Mensualidad, pk=mensualidad_id)
    
    if mensualidad.esta_pagada:
        messages.warning(request, "Esta mensualidad ya fue pagada.")
        return redirect("gestion:pagos")

    if request.method == "POST":
        medio_pago = request.POST.get("medio_pago")
        monto_recibido = request.POST.get("monto")
        
        if medio_pago and monto_recibido:
            mensualidad.esta_pagada = True
            mensualidad.fecha_pago = timezone.now()
            mensualidad.medio_pago = medio_pago
            mensualidad.monto = monto_recibido
            mensualidad.registrado_por = request.user
            mensualidad.save()
            
            messages.success(request, f"Pago registrado para {mensualidad.jugador.nombre_completo}.")
            return redirect("gestion:pagos")

    return render(request, "gestion/pagos/registrar_pago.html", {"mensualidad": mensualidad})

@login_required(login_url="cuentas:login")
def historial_pagos_jugador(request, jugador_id):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    jugador = get_object_or_404(Jugador.objects.select_related('categoria'), pk=jugador_id)
    mensualidades = Mensualidad.objects.filter(jugador=jugador).order_by("-anio", "-mes")
    
    total_pagado = sum(m.monto for m in mensualidades if m.esta_pagada and m.monto)
    total_pendiente = sum(m.monto for m in mensualidades if not m.esta_pagada and m.monto)

    return render(request, "gestion/pagos/historial_jugador.html", {
        "jugador": jugador,
        "mensualidades": mensualidades,
        "total_pagado": total_pagado,
        "total_pendiente": total_pendiente,
    })

@login_required(login_url="cuentas:login")
def deudores(request):
    if not _usuario_puede_ver_pagos(request):
        return redirect("cuentas:sin_permiso")

    categoria_id = request.GET.get("categoria", "")

    deudas = Mensualidad.objects.filter(esta_pagada=False).values(
        'jugador__id', 'jugador__nombre_completo', 'jugador__rut_jugador', 
        'jugador__categoria__nombre_categoria', 'jugador__categoria__id',
        'jugador__apoderado__telefono', 'jugador__apoderado__nombre_completo'
    ).annotate(
        total_deuda=Sum('monto'), 
        meses_pendientes=Count('id')
    ).order_by('-total_deuda')

    if categoria_id:
        deudas = deudas.filter(jugador__categoria__id=categoria_id)

    total_general = sum(d['total_deuda'] or 0 for d in deudas)

    return render(request, "gestion/pagos/deudores.html", {
        "deudas": deudas,
        "total_general": total_general,
        "categorias": Categoria.objects.all(),
        "categoria_seleccionada": categoria_id,
    })