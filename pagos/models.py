from django.conf import settings
from django.db import models


class Mensualidad(models.Model):
    MEDIOS_PAGO = (
        ("efectivo", "Efectivo"),
        ("transferencia", "Transferencia"),
        ("debito", "Débito"),
        ("credito", "Crédito"),
        ("webpay", "Webpay Plus"),
    )

    MESES = (
        (1, "Enero"),
        (2, "Febrero"),
        (3, "Marzo"),
        (4, "Abril"),
        (5, "Mayo"),
        (6, "Junio"),
        (7, "Julio"),
        (8, "Agosto"),
        (9, "Septiembre"),
        (10, "Octubre"),
        (11, "Noviembre"),
        (12, "Diciembre"),
    )

    jugador = models.ForeignKey("gestion.Jugador", on_delete=models.CASCADE)
    mes = models.PositiveSmallIntegerField(choices=MESES)
    anio = models.PositiveIntegerField()
    monto = models.DecimalField(max_digits=10, decimal_places=0, null=True, blank=True)
    fecha_vencimiento = models.DateField(null=True, blank=True)
    esta_pagada = models.BooleanField(default=False)
    fecha_pago = models.DateTimeField(null=True, blank=True)
    medio_pago = models.CharField(
        max_length=20,
        choices=MEDIOS_PAGO,
        blank=True,
        null=True,
    )
    registrado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    class Meta:
        unique_together = ("jugador", "mes", "anio")
        ordering = ["-anio", "-mes", "jugador__nombre_completo"]

    def __str__(self):
        return f"{self.jugador.nombre_completo} - {self.get_mes_display()} {self.anio}"


class PagoWebpay(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADO = "aprobado", "Aprobado"
        RECHAZADO = "rechazado", "Rechazado"
        CANCELADO = "cancelado", "Cancelado"
        REVISION = "revision", "En revisión"
        ERROR = "error", "Error de inicio"
        DEVUELTO = "devuelto", "Devuelto"
        DEVOLUCION_REVISION = "devolucion_revision", "Devoluci\u00f3n en revisi\u00f3n"

    mensualidad = models.ForeignKey(
        Mensualidad,
        on_delete=models.CASCADE,
        related_name="intentos_webpay",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="pagos_webpay",
    )
    orden_compra = models.CharField(max_length=26, unique=True)
    sesion_id = models.CharField(max_length=60, unique=True)
    token = models.CharField(max_length=64, blank=True, db_index=True)
    url_webpay = models.URLField(max_length=500, blank=True)
    monto = models.DecimalField(max_digits=10, decimal_places=0)
    estado = models.CharField(
        max_length=24,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    codigo_autorizacion = models.CharField(max_length=20, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_confirmacion = models.DateTimeField(null=True, blank=True)
    fecha_devolucion = models.DateTimeField(null=True, blank=True)
    tipo_devolucion = models.CharField(max_length=10, blank=True)
    devuelto_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="devoluciones_webpay",
    )

    class Meta:
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"Webpay {self.orden_compra} ({self.get_estado_display()})"