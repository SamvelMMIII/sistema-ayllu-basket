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
    apoderado = models.ForeignKey(
        Apoderado,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)
    nombre_completo = models.CharField(max_length=150)
    rama = models.CharField(max_length=10, choices=RAMA_PERSONA_CHOICES, default="varones")
    fecha_nacimiento = models.DateField()
    rut_jugador = models.CharField(max_length=15, unique=True)

    def __str__(self):
        return f"{self.nombre_completo} - {self.rut_jugador}"


class SolicitudInscripcion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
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
    correo_contacto = models.EmailField()
    nombre_apoderado = models.CharField(max_length=150, blank=True)
    rut_apoderado = models.CharField(max_length=15, blank=True)
    telefono_apoderado = models.CharField(max_length=20, blank=True)
    estado = models.CharField(
        max_length=10,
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