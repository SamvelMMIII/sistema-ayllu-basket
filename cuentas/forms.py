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
                "data-toggle-password-on-input": "true",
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

class UsuarioForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, label="Nombres", widget=forms.TextInput(attrs={"class": "field", "placeholder": "Nombres"}))
    last_name = forms.CharField(max_length=150, label="Apellidos", widget=forms.TextInput(attrs={"class": "field", "placeholder": "Apellidos"}))
    email = forms.EmailField(label="Correo electrónico", widget=forms.EmailInput(attrs={"class": "field", "placeholder": "correo@ejemplo.cl"}))
    password = forms.CharField(label="Contraseña", required=False, widget=forms.PasswordInput(attrs={"class": "field", "placeholder": "******", "autocomplete": "new-password"}))
    
    rol = forms.ChoiceField(
        choices=[
            (PerfilUsuario.Rol.TESORERA, "Tesorera"),
            (PerfilUsuario.Rol.SECRETARIA, "Secretaria"),
            (PerfilUsuario.Rol.ENTRENADOR, "Entrenador"),
        ],
        label="Rol en el sistema",
        widget=forms.Select(attrs={"class": "field"})
    )

    class Meta:
        model = PerfilUsuario
        fields = ["rut", "telefono", "rol"]
        widgets = {
            "rut": forms.TextInput( attrs={"class": "field", "placeholder": "RUT"}),
            "telefono": forms.TextInput(attrs={"class": "field", "placeholder": "+56 9 1234 5678"}),
        }
        labels = {
            "rut": "RUT del usuario",
            "telefono": "Teléfono de contacto",
        }

    def clean_rut(self):
        rut = self.cleaned_data.get("rut")
        if rut:
            rut_limpio = rut.replace(".", "").replace("-", "")
            if "-" not in rut:
                self.add_error("rut", "El RUT debe llevar guion. Ejemplo: 12345678-9")
            if len(rut_limpio) > 9:
                self.add_error("rut", "El RUT es demasiado largo.")
            if len(rut_limpio) < 9:
                self.add_error("rut", "El RUT es demasiado corto.")
            
            qs = User.objects.filter(username=rut)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.usuario_id)
            if qs.exists():
                self.add_error("rut", "Ya existe un usuario registrado con este RUT.")
        return rut 

    def clean_telefono(self):
        telefono = self.cleaned_data.get("telefono")
        if telefono:
            if len(telefono) > 9:
                self.add_error("telefono", "El teléfono no puede tener más de 9 dígitos.")
            if len(telefono) < 9:
                self.add_error("telefono", "El teléfono debe tener 9 dígitos.")
        return telefono

class PerfilCuentaForm(forms.Form):
    nombres = forms.CharField(
        max_length=30,
        label="Nombres",
        widget=forms.TextInput(attrs={"class": "field", "autocomplete": "given-name"}),
    )
    apellidos = forms.CharField(
        max_length=150,
        label="Apellidos",
        widget=forms.TextInput(attrs={"class": "field", "autocomplete": "family-name"}),
    )
    correo = forms.EmailField(
        label="Correo electr\u00f3nico",
        widget=forms.EmailInput(attrs={"class": "field", "autocomplete": "email"}),
    )
    telefono = forms.CharField(
        max_length=20,
        required=False,
        label="Tel\u00e9fono",
        widget=forms.TextInput(attrs={"class": "field", "autocomplete": "tel"}),
    )

    def __init__(self, *args, mostrar_telefono=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not mostrar_telefono:
            self.fields.pop("telefono")