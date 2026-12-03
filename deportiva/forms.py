from django import forms
from gestion.models import Categoria
from .models import Liga, Temporada


class TemporadaForm(forms.ModelForm):
    class Meta:
        model = Temporada
        fields = ["nombre", "fecha_inicio", "fecha_fin"]
        widgets = {
            "nombre": forms.TextInput(
                attrs={
                    "class": "field",
                    "placeholder": "Temporada 2026",
                }
            ),
            "fecha_inicio": forms.DateInput(
                attrs={"class": "field", "type": "date"}
            ),
            "fecha_fin": forms.DateInput(
                attrs={"class": "field", "type": "date"}
            ),
        }
        labels = {
            "nombre": "Nombre de la temporada",
            "fecha_inicio": "Fecha de inicio",
            "fecha_fin": "Fecha de término",
        }

    def clean(self):
        datos = super().clean()
        fecha_inicio = datos.get("fecha_inicio")
        fecha_fin = datos.get("fecha_fin")

        if fecha_inicio and fecha_fin and fecha_fin <= fecha_inicio:
            self.add_error(
                "fecha_fin",
                "La fecha de término debe ser posterior a la fecha de inicio.",
            )
        return datos


class LigaForm(forms.ModelForm):
    class Meta:
        model = Liga
        fields = ["nombre", "organizador", "temporada", "categorias"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "field"}),
            "organizador": forms.TextInput(attrs={"class": "field"}),
            "temporada": forms.Select(attrs={"class": "field"}),
            "categorias": forms.CheckboxSelectMultiple(
                attrs={"class": "category-options"}
            ),
        }
        labels = {
            "nombre": "Nombre de la liga",
            "organizador": "Organizador",
            "temporada": "Temporada",
            "categorias": "Categorías asociadas",
        }
        help_texts = {
            "categorias": "Selecciona las categorías del club que participarán en esta liga.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categorias"].queryset = Categoria.objects.order_by(
            "edad_minima",
            "nombre_categoria",
        )

    def clean(self):
        datos = super().clean()
        nombre = datos.get("nombre", "").strip()
        temporada = datos.get("temporada")

        if not nombre or not temporada:
            return datos

        ligas = Liga.objects.filter(
            nombre__iexact=nombre,
            temporada=temporada,
        )
        if self.instance.pk:
            ligas = ligas.exclude(pk=self.instance.pk)
        if ligas.exists():
            self.add_error(
                "nombre",
                "Ya existe una liga con ese nombre en la temporada seleccionada.",
            )
        return datos