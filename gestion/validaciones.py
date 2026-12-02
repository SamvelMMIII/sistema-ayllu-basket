import re
from django.core.exceptions import ValidationError
from django.utils import timezone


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


def calcular_edad(fecha_nacimiento):
    hoy = timezone.localdate()
    edad = hoy.year - fecha_nacimiento.year

    if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
        edad -= 1
    return edad