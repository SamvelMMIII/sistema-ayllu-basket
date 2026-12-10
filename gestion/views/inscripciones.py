from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.encoding import force_bytes
from django.utils.html import strip_tags
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.http import require_POST

from cuentas import notificaciones as messages
from cuentas.models import PerfilUsuario

from ..forms import RechazoSolicitudForm
from ..models import (
    RAMA_PERSONA_CHOICES,
    Apoderado,
    Jugador,
    SolicitudInscripcion,
)
from ..permisos import _usuario_puede_gestionar
from ..reglas import _categoria_por_nacimiento, _es_menor_de_edad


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
        "cuentas/autenticacion/activar_cuenta.html",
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
        "gestion/inscripciones/revisar_solicitud.html",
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
        "gestion/inscripciones/solicitudes_inscripcion.html",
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