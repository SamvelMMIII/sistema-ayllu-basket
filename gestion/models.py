from django.conf import settings
from django.db import models
from django.utils import timezone


RAMA_CHOICES = (
    ("mixta", "Mixta"),
    ("damas", "Damas"),
    ("varones", "Varones"),
)

RAMA_PERSONA_CHOICES = (
    ("damas", "Damas"),
    ("varones", "Varones"),
)

class Apoderado(models.Model):
    nombre_completo = models.CharField(max_length=150)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField()
    rut_apoderado = models.CharField(max_length=15, unique=True)

    def __str__(self):
        return self.nombre_completo

class Categoria(models.Model):
    nombre_categoria = models.CharField(max_length=100, unique=True)
    rama = models.CharField(max_length=10, choices=RAMA_CHOICES, default="varones")
    edad_minima = models.PositiveSmallIntegerField()
    edad_maxima = models.PositiveSmallIntegerField(null=True, blank=True)
    precio_mensualidad = models.DecimalField(max_digits=10, decimal_places=0, null=True, blank=True)
    entrenadores = models.ManyToManyField(
        "cuentas.PerfilUsuario",
        related_name="categorias_a_cargo",
        blank=True,
    )

    @property
    def anio_inicio(self):
        if self.edad_maxima is None:
            return None
        return timezone.localdate().year - self.edad_maxima

    @property
    def anio_fin(self):
        return timezone.localdate().year - self.edad_minima

    def __str__(self):
        return self.nombre_categoria

class Jugador(models.Model):
    apoderado = models.ForeignKey(Apoderado, on_delete=models.PROTECT, null=True, blank=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)
    nombre_completo = models.CharField(max_length=150)
    rama = models.CharField(max_length=10, choices=RAMA_PERSONA_CHOICES, default="varones")
    fecha_nacimiento = models.DateField()
    rut_jugador = models.CharField(max_length=15, unique=True)
    telefono = models.CharField(max_length=20, blank=True)
    correo_contacto = models.EmailField(blank=True)
    tiene_condicion_salud = models.BooleanField(default=False)
    detalle_salud = models.TextField(blank=True)
    contacto_emergencia_nombre = models.CharField(max_length=120, blank=True)
    contacto_emergencia_telefono = models.CharField(max_length=20, blank=True)
    autoriza_uso_datos_salud = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.nombre_completo} - {self.rut_jugador}"


class SolicitudInscripcion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Preinscripción pendiente"
        ENTREVISTA_PROGRAMADA = "entrevista_programada", "Entrevista programada"
        ENTREVISTA_REALIZADA = "entrevista_realizada", "Entrevista realizada"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    nombre_jugador = models.CharField(max_length=150)
    rut_jugador = models.CharField(max_length=15)
    fecha_nacimiento = models.DateField()
    rama = models.CharField(
        max_length=10,
        choices=RAMA_PERSONA_CHOICES,
        blank=True,
        default="",
    )
    telefono_jugador = models.CharField(max_length=20, blank=True)
    correo_contacto = models.EmailField()
    tiene_condicion_salud = models.BooleanField(default=False)
    detalle_salud = models.TextField(blank=True)
    contacto_emergencia_nombre = models.CharField(max_length=120, blank=True)
    contacto_emergencia_telefono = models.CharField(max_length=20, blank=True)
    autoriza_uso_datos_salud = models.BooleanField(default=False)
    fecha_entrevista = models.DateTimeField(null=True, blank=True)
    nombre_apoderado = models.CharField(max_length=150, blank=True)
    rut_apoderado = models.CharField(max_length=15, blank=True)
    telefono_apoderado = models.CharField(max_length=20, blank=True)
    estado = models.CharField(
        max_length=25,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    fecha_solicitud = models.DateTimeField(auto_now_add=True)
    motivo_rechazo = models.TextField(blank=True)
    revisado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="solicitudes_inscripcion_revisadas",
    )
    fecha_revision = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-fecha_solicitud"]
        verbose_name = "solicitud de inscripción"
        verbose_name_plural = "solicitudes de inscripción"

    def __str__(self):
        return f"{self.nombre_jugador} ({self.get_estado_display()})"

class HistoriaClub(models.Model):
    titulo = models.CharField(max_length=120)
    introduccion = models.TextField()

    class Meta:
        verbose_name = "historia del club"
        verbose_name_plural = "historia del club"

    def __str__(self):
        return self.titulo


class HitoClub(models.Model):
    titulo = models.CharField(max_length=150)
    descripcion = models.TextField()
    orden = models.PositiveSmallIntegerField(default=0)
    publicado = models.BooleanField(default=True)

    class Meta:
        ordering = ["orden", "pk"]
        verbose_name = "hito del club"
        verbose_name_plural = "hitos del club"

    def __str__(self):
        return self.titulo

class Mensualidad(models.Model):
    MEDIOS_PAGO = (
        ("efectivo", "Efectivo"),
        ("transferencia", "Transferencia"),
        ("debito", "Débito"),
        ("credito", "Crédito"),
    )
    
    MESES = (
        (1, "Enero"), (2, "Febrero"), (3, "Marzo"), (4, "Abril"),
        (5, "Mayo"), (6, "Junio"), (7, "Julio"), (8, "Agosto"),
        (9, "Septiembre"), (10, "Octubre"), (11, "Noviembre"), (12, "Diciembre"),
    )

    jugador = models.ForeignKey(Jugador, on_delete=models.CASCADE)
    mes = models.PositiveSmallIntegerField(choices=MESES)
    anio = models.PositiveIntegerField()
    monto = models.DecimalField(max_digits=10, decimal_places=0, null=True, blank=True)
    esta_pagada = models.BooleanField(default=False)
    fecha_pago = models.DateTimeField(null=True, blank=True)
    medio_pago = models.CharField(max_length=20, choices=MEDIOS_PAGO, blank=True, null=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        unique_together = ('jugador', 'mes', 'anio')
        ordering = ['-anio', '-mes', 'jugador__nombre_completo']

    def __str__(self):
        return f"{self.jugador.nombre_completo} - {self.get_mes_display()} {self.anio}"