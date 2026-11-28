from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q

User = get_user_model()


class InicioSesionForm(AuthenticationForm):
    username = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "class": "field",
                "autocomplete": "username",
                "placeholder": "nombre@correo.cl",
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
        correo = self.cleaned_data.get("username", "").strip().lower()
        if correo:
            usuario = User.objects.filter(
                Q(email__iexact=correo) | Q(username__iexact=correo)
            ).first()
            if usuario:
                self.cleaned_data["username"] = usuario.get_username()

        return super().clean()
