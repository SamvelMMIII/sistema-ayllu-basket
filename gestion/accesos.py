from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.crypto import get_random_string
from django.utils.encoding import force_bytes
from django.utils.html import strip_tags
from django.utils.http import urlsafe_base64_encode

from cuentas.models import PerfilUsuario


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
        raise IntegrityError("El RUT ya está vinculado a otra cuenta.")

    perfil = perfil_rut or perfil_persona
    if perfil:
        if perfil.rol != rol:
            raise IntegrityError("El RUT ya tiene otro rol de acceso.")
        if perfil.jugador_id not in (None, jugador.pk if jugador else None):
            raise IntegrityError("El jugador ya está vinculado a otra cuenta.")
        if perfil.apoderado_id not in (None, apoderado.pk if apoderado else None):
            raise IntegrityError("El apoderado ya está vinculado a otra cuenta.")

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
            raise IntegrityError("El RUT ya está asociado a una cuenta del club.")
        if usuario.email and usuario.email.casefold() != correo.casefold():
            raise IntegrityError("El RUT ya está asociado a otro correo.")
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