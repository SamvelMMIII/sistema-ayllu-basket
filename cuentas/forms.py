from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm as FormularioCambioContrasena,
    PasswordResetForm,
    SetPasswordForm,
)
from django.core.exceptions import ValidationError
from django.db.models import Q
from gestion.validaciones import normalizar_rut
from .models import PerfilUsuario

User = get_user_model()


class InicioSesionForm(AuthenticationForm):
    username = forms.CharField(
        label="Correo electrónico o RUT",
        widget=forms.TextInput(
            attrs={
                "class": "field",
                "autocomplete": "username",
                "placeholder": "correo@ejemplo.cl o 12.345.678-9",
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "field",
                "autocomplete": "current-password",
                "placeholder": "Tu contraseña",
            }
        ),
    )

    def clean(self):
        identificador = self.cleaned_data.get("username", "").strip()
        if "@" in identificador:
            usuario = User.objects.filter(
                Q(email__iexact=identificador)
                | Q(username__iexact=identificador)
            ).first()
            if usuario:
                self.cleaned_data["username"] = usuario.get_username()
        elif identificador:
            try:
                rut = normalizar_rut(identificador)
            except ValidationError:
                rut = ""
            if rut:
                perfil = PerfilUsuario.objects.select_related("usuario").filter(
                    rut=rut
                ).first()
                if perfil:
                    self.cleaned_data["username"] = perfil.usuario.get_username()
        return super().clean()


class RecuperarContrasenaForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].label = "Correo electrónico de la cuenta"
        self.fields["email"].widget.attrs.update(
            {
                "class": "field",
                "autocomplete": "email",
                "placeholder": "correo@ejemplo.cl",
            }
        )


class CambiarContrasenaForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = "Nueva contraseña"
        self.fields["new_password1"].widget.attrs.update(
            {"class": "field", "autocomplete": "new-password"}
        )
        self.fields["new_password2"].label = "Confirma la nueva contraseña"
        self.fields["new_password2"].widget.attrs.update(
            {"class": "field", "autocomplete": "new-password"}
        )


class ContrasenaCuentaForm(FormularioCambioContrasena):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Contraseña actual"
        self.fields["old_password"].widget.attrs.update(
            {"class": "field", "autocomplete": "current-password"}
        )
        self.fields["new_password1"].label = "Nueva contraseña"
        self.fields["new_password1"].widget.attrs.update(
            {"class": "field", "autocomplete": "new-password"}
        )
        self.fields["new_password2"].label = "Confirma la nueva contraseña"
        self.fields["new_password2"].widget.attrs.update(
            {"class": "field", "autocomplete": "new-password"}
        )