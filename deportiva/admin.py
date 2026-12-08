from django.contrib import admin

from gestion.admin import AdminSoloSuperusuario

from .models import (
    AsistenciaEntrenamiento,
    Entrenamiento,
    Liga,
    Partido,
    Temporada,
)


@admin.register(Temporada)
class TemporadaAdmin(AdminSoloSuperusuario):
    list_display = ("nombre", "fecha_inicio", "fecha_fin")
    search_fields = ("nombre",)


@admin.register(Liga)
class LigaAdmin(AdminSoloSuperusuario):
    list_display = ("nombre", "organizador", "temporada")
    list_filter = ("temporada",)
    search_fields = ("nombre", "organizador")



@admin.register(Partido)
class PartidoAdmin(AdminSoloSuperusuario):
    list_display = (
        "liga", "categoria", "rival", "fecha", "hora", "recinto",
        "puntos_ayllu", "puntos_rival",
    )
    list_filter = ("liga", "categoria", "fecha")
    search_fields = ("rival", "recinto")


@admin.register(Entrenamiento)
class EntrenamientoAdmin(AdminSoloSuperusuario):
    list_display = (
        "categoria",
        "fecha",
        "hora_inicio",
        "hora_termino",
        "recinto",
    )
    list_filter = ("categoria", "fecha")
    search_fields = ("recinto", "plan")


@admin.register(AsistenciaEntrenamiento)
class AsistenciaEntrenamientoAdmin(AdminSoloSuperusuario):
    list_display = ("jugador", "entrenamiento", "asistio")
    list_filter = ("asistio", "entrenamiento__fecha", "entrenamiento__categoria")
    search_fields = ("jugador__nombre_completo", "jugador__rut_jugador")