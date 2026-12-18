from django import forms

from .models import Mensualidad


class AsignarMensualidadForm(forms.ModelForm):
    monto = forms.DecimalField(
        label="Monto de la mensualidad (CLP)",
        min_value=1,
        max_digits=10,
        decimal_places=0,
        widget=forms.NumberInput(attrs={"class": "field", "min": 1, "step": 1}),
    )
    fecha_vencimiento = forms.DateField(
        label="Fecha límite de pago",
        widget=forms.DateInput(
            attrs={"class": "field", "type": "date"},
            format="%Y-%m-%d",
        ),
    )

    class Meta:
        model = Mensualidad
        fields = ["monto", "fecha_vencimiento"]


class RegistrarPagoForm(forms.Form):
    monto = forms.DecimalField(
        label="Monto del pago (CLP)",
        min_value=1,
        max_digits=10,
        decimal_places=0,
        error_messages={
            "min_value": "El monto debe ser mayor que $0.",
            "max_digits": "El monto supera el máximo permitido.",
            "max_decimal_places": "Ingresa el monto en pesos enteros, sin decimales.",
        },
        widget=forms.NumberInput(
            attrs={"class": "field", "min": "1", "step": "1"}
        ),
    )
    medio_pago = forms.ChoiceField(
        label="Medio de pago",
        choices=[opcion for opcion in Mensualidad.MEDIOS_PAGO if opcion[0] != "webpay"],
        widget=forms.Select(attrs={"class": "field"}),
    )