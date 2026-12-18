from django import forms
from django.utils import timezone
from gestion.models import Categoria
from gestion.permisos import _categorias_entrenador
from .models import Entrenamiento, Liga, Partido, Temporada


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
                attrs={"class": "field", "type": "date"},
                format="%Y-%m-%d",
            ),
            "fecha_fin": forms.DateInput(
                attrs={"class": "field", "type": "date"},
                format="%Y-%m-%d",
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

        categorias = datos.get("categorias")
        if self.instance.pk and categorias is not None:
            categorias_seleccionadas = [
                categoria.pk for categoria in categorias
            ]
            tiene_partidos_sin_categoria = (
                Categoria.objects
                .filter(partidos__liga=self.instance)
                .exclude(pk__in=categorias_seleccionadas)
                .exists()
            )
            if tiene_partidos_sin_categoria:
                self.add_error(
                    "categorias",
                    "No puedes quitar categorías que ya tienen partidos programados.",
                )
        return datos


class PartidoForm(forms.ModelForm):
    class Meta:
        model = Partido
        fields = ["categoria", "rival", "fecha", "hora", "recinto"]
        widgets = {
            "categoria": forms.Select(attrs={"class": "field"}),
            "rival": forms.TextInput(
                attrs={"class": "field", "placeholder": "Nombre del equipo rival"}
            ),
            "fecha": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"class": "field", "type": "date"},
            ),
            "hora": forms.TimeInput(
                attrs={"class": "field", "type": "time"}
            ),
            "recinto": forms.TextInput(
                attrs={"class": "field", "placeholder": "Gimnasio o cancha"}
            ),
        }
        labels = {
            "categoria": "Categoría",
            "rival": "Equipo rival",
            "fecha": "Fecha del partido",
            "hora": "Hora",
            "recinto": "Recinto",
        }

    def __init__(self, liga, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.liga = liga
        self.instance.liga = liga
        self.fields["categoria"].queryset = liga.categorias.order_by(
            "edad_minima",
            "nombre_categoria",
        )

class ResultadoPartidoForm(forms.ModelForm):
    puntos_ayllu = forms.IntegerField(
        min_value=0,
        label="Puntos de Ayllu Basket",
        widget=forms.NumberInput(
            attrs={"class": "field", "min": 0}
        ),
    )
    puntos_rival = forms.IntegerField(
        min_value=0,
        label="Puntos del equipo rival",
        widget=forms.NumberInput(
            attrs={"class": "field", "min": 0}
        ),
    )

    class Meta:
        model = Partido
        fields = ["puntos_ayllu", "puntos_rival"]


class EntrenamientoForm(forms.ModelForm):
    class Meta:
        model = Entrenamiento
        fields = [
            "categoria",
            "fecha",
            "hora_inicio",
            "hora_termino",
            "recinto",
            "plan",
        ]
        widgets = {
            "categoria": forms.Select(attrs={"class": "field"}),
            "fecha": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"class": "field", "type": "date"},
            ),
            "hora_inicio": forms.TimeInput(
                attrs={"class": "field", "type": "time"}
            ),
            "hora_termino": forms.TimeInput(
                attrs={"class": "field", "type": "time"}
            ),
            "recinto": forms.TextInput(
                attrs={
                    "class": "field",
                    "placeholder": "Gimnasio o cancha",
                }
            ),
            "plan": forms.Textarea(
                attrs={
                    "class": "field",
                    "rows": 4,
                    "placeholder": "Objetivo o contenido del entrenamiento",
                }
            ),
        }
        labels = {
            "categoria": "Categoría",
            "fecha": "Fecha",
            "hora_inicio": "Hora de inicio",
            "hora_termino": "Hora de término",
            "recinto": "Recinto",
            "plan": "Plan del entrenamiento",
        }

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        categorias = Categoria.objects.all()
        perfil = getattr(request.user, "perfil", None) if request else None
        if perfil and perfil.rol == "entrenador" and not request.user.is_superuser:
            categorias = _categorias_entrenador(request)
        self.fields["categoria"].queryset = categorias.order_by(
            "edad_minima", "nombre_categoria"
        )

    def clean_fecha(self):
        fecha = self.cleaned_data["fecha"]
        if fecha < timezone.localdate():
            fecha_original = getattr(self.instance, "fecha", None)
            if not self.instance.pk or fecha != fecha_original:
                raise forms.ValidationError(
                    "Selecciona hoy o una fecha futura."
                )
        return fecha

    def clean(self):
        datos = super().clean()
        categoria = datos.get("categoria")
        fecha = datos.get("fecha")
        hora_inicio = datos.get("hora_inicio")

        if categoria and fecha and hora_inicio:
            existentes = Entrenamiento.objects.filter(
                categoria=categoria,
                fecha=fecha,
                hora_inicio=hora_inicio,
            )
            if self.instance.pk:
                existentes = existentes.exclude(pk=self.instance.pk)
            if existentes.exists():
                self.add_error(
                    "hora_inicio",
                    "Ya existe un entrenamiento de esta categoría a esa hora.",
                )

        return datos