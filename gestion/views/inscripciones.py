from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cuentas import notificaciones as messages
from cuentas.models import PerfilUsuario

from ..accesos import _crear_cuenta_de_acceso, _enviar_enlace_activacion
from ..forms import RechazoSolicitudForm
from ..models import (
    RAMA_PERSONA_CHOICES,
    Apoderado,
    Jugador,
    SolicitudInscripcion,
)
from ..permisos import _usuario_puede_gestionar
from ..reglas import _categoria_por_nacimiento, _es_menor_de_edad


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
                correo_contacto=solicitud.correo_contacto,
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