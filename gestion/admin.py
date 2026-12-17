from django import forms
from django.contrib import admin
from .forms import ActualizarJugadorForm, CategoriaForm
from .models import (
    Apoderado,
    Categoria,
    HistoriaClub,
    HitoClub,
    Jugador,
    SolicitudInscripcion,
)
from .validaciones import normalizar_rut

class AdminSoloSuperusuario(admin.ModelAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

class ApoderadoAdminForm(forms.ModelForm):
    class Meta:
        model = Apoderado
        fields = "__all__"

    def clean_rut_apoderado(self):
        return normalizar_rut(self.cleaned_data["rut_apoderado"])


@admin.register(Apoderado)
class ApoderadoAdmin(AdminSoloSuperusuario):
    form = ApoderadoAdminForm


@admin.register(Categoria)
class CategoriaAdmin(AdminSoloSuperusuario):
    form = CategoriaForm


@admin.register(HistoriaClub)
class HistoriaClubAdmin(AdminSoloSuperusuario):
    list_display = ("titulo",)


@admin.register(HitoClub)
class HitoClubAdmin(AdminSoloSuperusuario):
    list_display = ("titulo", "orden", "publicado")
    list_filter = ("publicado",)
    search_fields = ("titulo", "descripcion")


@admin.register(Jugador)
class JugadorAdmin(AdminSoloSuperusuario):
    form = ActualizarJugadorForm


@admin.register(SolicitudInscripcion)
class SolicitudInscripcionAdmin(AdminSoloSuperusuario):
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
        "fecha_entrevista",
        "nombre_apoderado",
        "rut_apoderado",
        "telefono_apoderado",
        "estado",
        "fecha_solicitud",
        "motivo_rechazo",
        "revisado_por",
        "fecha_revision",
    )