from django.contrib import admin

from .models import Mensualidad, PagoWebpay


@admin.register(Mensualidad)
class MensualidadAdmin(admin.ModelAdmin):
    list_display = ("jugador", "mes", "anio", "monto", "esta_pagada", "fecha_vencimiento")
    list_filter = ("esta_pagada", "anio", "mes")
    search_fields = ("jugador__nombre_completo", "jugador__rut_jugador")


@admin.register(PagoWebpay)
class PagoWebpayAdmin(admin.ModelAdmin):
    list_display = (
        "orden_compra",
        "mensualidad",
        "monto",
        "estado",
        "fecha_creacion",
        "fecha_devolucion",
        "devuelto_por",
    )
    list_filter = ("estado",)
    search_fields = ("orden_compra", "mensualidad__jugador__nombre_completo")
    readonly_fields = (
        "mensualidad",
        "usuario",
        "orden_compra",
        "sesion_id",
        "token",
        "monto",
        "estado",
        "codigo_autorizacion",
        "fecha_creacion",
        "fecha_confirmacion",
        "fecha_devolucion",
        "tipo_devolucion",
        "devuelto_por",
    )