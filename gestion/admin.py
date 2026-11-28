from django.contrib import admin

from .models import Apoderado, Categoria, Jugador, SolicitudInscripcion

admin.site.register(Apoderado)
admin.site.register(Categoria)
admin.site.register(Jugador)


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
