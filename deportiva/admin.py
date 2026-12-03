from django.contrib import admin

from gestion.admin import AdminSoloSuperusuario
from .models import Liga, Temporada


@admin.register(Temporada)
class TemporadaAdmin(AdminSoloSuperusuario):
    list_display = ("nombre", "fecha_inicio", "fecha_fin")
    search_fields = ("nombre",)


@admin.register(Liga)
class LigaAdmin(AdminSoloSuperusuario):
    list_display = ("nombre", "organizador", "temporada")
    list_filter = ("temporada",)
    search_fields = ("nombre", "organizador")