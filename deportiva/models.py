from django.db import models
from django.utils import timezone


class Temporada(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()

    class Meta:
        ordering = ["-fecha_inicio", "nombre"]
        verbose_name = "temporada"
        verbose_name_plural = "temporadas"

    @property
    def estado(self):
        hoy = timezone.localdate()
        if hoy < self.fecha_inicio:
            return "Próxima"
        if hoy > self.fecha_fin:
            return "Finalizada"
        return "En curso"

    def __str__(self):
        return self.nombre


class Liga(models.Model):
    nombre = models.CharField(max_length=100)
    organizador = models.CharField(max_length=100, blank=True)
    temporada = models.ForeignKey(
        Temporada,
        on_delete=models.PROTECT,
        related_name="ligas",
    )
    categorias = models.ManyToManyField(
        "gestion.Categoria",
        related_name="ligas",
        blank=True,
    )

    class Meta:
        ordering = ["-temporada__fecha_inicio", "nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["nombre", "temporada"],
                name="liga_nombre_temporada_unico",
            ),
        ]
        verbose_name = "liga"
        verbose_name_plural = "ligas"

    def __str__(self):
        return f"{self.nombre} ({self.temporada.nombre})"