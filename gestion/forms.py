import re

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Apoderado, Jugador, SolicitudInscripcion, Categoria

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre_categoria", "anio_inicio", "anio_fin"]

class ApoderadoForm(forms.ModelForm):
    class Meta:
        model = Apoderado
        fields = ['nombre_completo', 'rut_apoderado', 'telefono', 'correo']
        widgets = {
            'nombre_completo': forms.TextInput(attrs={'class': 'field', 'placeholder': 'Nombre y apellido'}),
            'rut_apoderado': forms.TextInput(attrs={'class': 'field', 'placeholder': 'RUT con dígito verificador'}),
            'telefono': forms.TextInput(attrs={'class': 'field', 'placeholder': '+56 9 1234 5678'}),
            'correo': forms.EmailInput(attrs={'class': 'field', 'placeholder': 'correo@ejemplo.cl'}),
        }
        labels = {
            'nombre_completo': 'Nombre completo',
            'rut_apoderado': 'RUT',
            'telefono': 'Teléfono',
            'correo': 'Correo electrónico',
        }


class JugadorForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['apoderado'].empty_label = 'Sin apoderado (jugador adulto)'

    class Meta:
        model = Jugador
        fields = ['nombre_completo', 'rut_jugador', 'fecha_nacimiento', 'apoderado']
        widgets = {
            'nombre_completo': forms.TextInput(attrs={'class': 'field', 'placeholder': 'Nombre y apellido'}),
            'rut_jugador': forms.TextInput(attrs={'class': 'field', 'placeholder': 'RUT con dígito verificador'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': 'field', 'type': 'date'}),
            'apoderado': forms.Select(attrs={'class': 'field'}),
        }
        labels = {
            'nombre_completo': 'Nombre del jugador',
            'rut_jugador': 'RUT del jugador',
            'fecha_nacimiento': 'Fecha de nacimiento',
            'apoderado': 'Apoderado responsable',
        }


class ActualizarJugadorForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['apoderado'].empty_label = 'Sin apoderado (jugador adulto)'

    class Meta:
        model = Jugador
        fields = ['nombre_completo', 'rut_jugador', 'fecha_nacimiento', 'categoria', 'apoderado']
        widgets = {
            'nombre_completo': forms.TextInput(attrs={'class': 'field', 'autocomplete': 'name'}),
            'rut_jugador': forms.TextInput(attrs={'class': 'field', 'placeholder': 'RUT con dígito verificador'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': 'field', 'type': 'date'}),
            'categoria': forms.Select(attrs={'class': 'field'}),
            'apoderado': forms.Select(attrs={'class': 'field'}),
        }
        labels = {
            'nombre_completo': 'Nombre completo',
            'rut_jugador': 'RUT del jugador',
            'fecha_nacimiento': 'Fecha de nacimiento',
            'categoria': 'Categoría',
            'apoderado': 'Apoderado responsable',
        }


def normalizar_rut(valor):
    rut = re.sub(r"[.\s-]", "", valor or "").upper()
    if len(rut) < 2 or len(rut) > 9 or not rut[:-1].isdigit():
        raise ValidationError("Ingresa un RUT válido.")

    numero = rut[:-1]
    if int(numero) == 0:
        raise ValidationError("Ingresa un RUT válido.")

    suma = 0
    factor = 2

    for digito in reversed(numero):
        suma += int(digito) * factor
        factor = 2 if factor == 7 else factor + 1

    resultado = 11 - suma % 11
    if resultado == 11:
        digito_esperado = "0"
    elif resultado == 10:
        digito_esperado = "K"
    else:
        digito_esperado = str(resultado)

    if rut[-1] != digito_esperado:
        raise ValidationError("El dígito verificador del RUT no es válido.")

    return f"{int(numero)}-{digito_esperado}"


class SolicitudInscripcionForm(forms.ModelForm):
    class Meta:
        model = SolicitudInscripcion
        fields = [
            "nombre_jugador",
            "rut_jugador",
            "fecha_nacimiento",
            "correo_contacto",
            "nombre_apoderado",
            "rut_apoderado",
            "telefono_apoderado",
        ]
        widgets = {
            "nombre_jugador": forms.TextInput(
                attrs={
                    "class": "field",
                    "autocomplete": "name",
                }
            ),
            "rut_jugador": forms.TextInput(
                attrs={
                    "class": "field",
                    "placeholder": "RUT con dígito verificador",
                }
            ),
            "fecha_nacimiento": forms.DateInput(
                attrs={
                    "class": "field",
                    "type": "date",
                }
            ),
            "correo_contacto": forms.EmailInput(
                attrs={
                    "class": "field",
                    "autocomplete": "email",
                }
            ),
            "nombre_apoderado": forms.TextInput(
                attrs={
                    "class": "field",
                    "autocomplete": "name",
                }
            ),
            "rut_apoderado": forms.TextInput(
                attrs={
                    "class": "field",
                    "placeholder": "RUT con dígito verificador",
                }
            ),
            "telefono_apoderado": forms.TextInput(
                attrs={
                    "class": "field",
                    "autocomplete": "tel",
                }
            ),
        }
        labels = {
            "nombre_jugador": "Nombre completo del jugador",
            "rut_jugador": "RUT del jugador",
            "fecha_nacimiento": "Fecha de nacimiento",
            "correo_contacto": "Correo de contacto (apoderado si es menor)",
            "nombre_apoderado": "Nombre completo del apoderado",
            "rut_apoderado": "RUT del apoderado",
            "telefono_apoderado": "Teléfono del apoderado",
        }

    def clean_rut_jugador(self):
        rut = normalizar_rut(self.cleaned_data["rut_jugador"])
        jugadores = Jugador.objects.values_list(
            "rut_jugador",
            flat=True,
        )
        if self._rut_en_lista(rut, jugadores):
            raise ValidationError("Ya existe un jugador con este RUT.")

        solicitudes = SolicitudInscripcion.objects.filter(
            estado=SolicitudInscripcion.Estado.PENDIENTE
        ).values_list("rut_jugador", flat=True)
        if self._rut_en_lista(rut, solicitudes):
            raise ValidationError(
                "Ya existe una solicitud pendiente para este RUT."
            )

        return rut

    def clean_rut_apoderado(self):
        rut = self.cleaned_data.get("rut_apoderado", "").strip()
        if not rut:
            return ""
        return normalizar_rut(rut)

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha > timezone.localdate():
            raise ValidationError(
                "La fecha de nacimiento no puede ser futura."
            )
        return fecha

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha_nacimiento")
        if not fecha:
            return datos

        hoy = timezone.localdate()
        edad = hoy.year - fecha.year - (
            (hoy.month, hoy.day) < (fecha.month, fecha.day)
        )
        if edad < 18:
            campos_apoderado = [
                "nombre_apoderado",
                "rut_apoderado",
                "telefono_apoderado",
            ]
            for campo in campos_apoderado:
                if not datos.get(campo):
                    self.add_error(
                        campo,
                        "Este dato es obligatorio para inscribir a un menor.",
                    )

        return datos

    @staticmethod
    def _rut_en_lista(rut, lista):
        for rut_guardado in lista:
            try:
                if normalizar_rut(rut_guardado) == rut:
                    return True
            except ValidationError:
                continue

        return False

class RechazoSolicitudForm(forms.Form):
    motivo_rechazo = forms.CharField(
        label="Motivo del rechazo",
        max_length=500,
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": "Explica brevemente por qué se rechaza la solicitud.",
            }
        ),
    )