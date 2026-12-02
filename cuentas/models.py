from django.conf import settings
from django.db import models


class PerfilUsuario(models.Model):
    class Rol(models.TextChoices):
        TESORERA = "tesorera", "Tesorera"
        SECRETARIA = "secretaria", "Secretaria"
        PRESIDENTE = "presidente", "Presidente"
        ENTRENADOR = "entrenador", "Entrenador"
        APODERADO = "apoderado", "Apoderado"
        JUGADOR = "jugador", "Jugador"

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="perfil",
    )
    rut = models.CharField(
        max_length=12,
        unique=True,
        null=True,
        blank=True,
        verbose_name="RUT",
    )
    telefono = models.CharField(max_length=20, blank=True)
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.APODERADO)
    jugador = models.OneToOneField(
        "gestion.Jugador",
        on_delete=models.SET_NULL,
        related_name="perfil_usuario",
        null=True,
        blank=True,
    )
    apoderado = models.OneToOneField(
        "gestion.Apoderado",
        on_delete=models.SET_NULL,
        related_name="perfil_usuario",
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.usuario.get_full_name() or self.usuario.email} ({self.get_rol_display()})"