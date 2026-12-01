from django import forms
from django.contrib import admin
from .forms import ActualizarJugadorForm, CategoriaForm
from .validaciones import normalizar_rut
from .models import Apoderado, Categoria, Jugador, SolicitudInscripcion

class ApoderadoAdminForm(forms.ModelForm):
    class Meta:
        model = Apoderado
        fields = "__all__"

    def clean_rut_apoderado(self):
        return normalizar_rut(self.cleaned_data["rut_apoderado"])


@admin.register(Apoderado)
class ApoderadoAdmin(admin.ModelAdmin):
    form = ApoderadoAdminForm


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    form = CategoriaForm


@admin.register(Jugador)
class JugadorAdmin(admin.ModelAdmin):
    form = ActualizarJugadorForm


@admin.register(SolicitudInscripcion)
class SolicitudInscripcionAdmin(admin.ModelAdmin):
    list_display = (
        "nombre_jugador",
        "rut_jugador",
        "fecha_solicitud",
        "estado",
        "revisado_por",
        "fecha_revision",
    )
    list_filter = ("estado",)
    search_fields = ("nombre_jugador", "rut_jugador", "correo_contacto")
    readonly_fields = (
        "nombre_jugador",
        "rut_jugador",
        "fecha_nacimiento",
        "correo_contacto",
        "nombre_apoderado",
        "rut_apoderado",
        "telefono_apoderado",
        "estado",
        "fecha_solicitud",
        "motivo_rechazo",
        "revisado_por",
        "fecha_revision",
    )