from django.db.models import Q
from django.utils import timezone

from .models import Categoria
from .validaciones import calcular_edad


def _es_menor_de_edad(fecha_nacimiento):
    return calcular_edad(fecha_nacimiento) < 18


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