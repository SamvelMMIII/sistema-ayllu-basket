from django.core.exceptions import ValidationError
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


class Partido(models.Model):
    liga = models.ForeignKey(
        Liga,
        on_delete=models.PROTECT,
        related_name="partidos",
    )
    categoria = models.ForeignKey(
        "gestion.Categoria",
        on_delete=models.PROTECT,
        related_name="partidos",
    )
    rival = models.CharField(max_length=100)
    fecha = models.DateField()
    hora = models.TimeField()
    recinto = models.CharField(max_length=120)
    puntos_ayllu = models.PositiveSmallIntegerField(null=True, blank=True)
    puntos_rival = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["fecha", "hora", "categoria__nombre_categoria"]
        verbose_name = "partido"
        verbose_name_plural = "partidos"

    def clean(self):
        errores = {}

        if self.fecha:
            if self.fecha < timezone.localdate():
                errores["fecha"] = (
                    "No se pueden programar partidos en fechas pasadas."
                )
            if self.liga_id and self.fecha >= timezone.localdate():
                temporada = self.liga.temporada
                if not (
                    temporada.fecha_inicio <= self.fecha <= temporada.fecha_fin
                ):
                    errores["fecha"] = (
                        "La fecha debe estar dentro de la temporada de la liga."
                    )

        if self.liga_id and self.categoria_id:
            if not self.liga.categorias.filter(pk=self.categoria_id).exists():
                errores["categoria"] = (
                    "La categoría seleccionada no está asociada a esta liga."
                )

        tiene_puntos_ayllu = self.puntos_ayllu is not None
        tiene_puntos_rival = self.puntos_rival is not None

        if tiene_puntos_ayllu != tiene_puntos_rival:
            errores["puntos_rival"] = (
                "Ingresa el puntaje de ambos equipos."
            )
        elif tiene_puntos_ayllu and tiene_puntos_rival:
            if self.fecha and self.fecha > timezone.localdate():
                errores["puntos_ayllu"] = (
                    "El resultado se puede registrar después del partido."
                )
            if self.puntos_ayllu == self.puntos_rival:
                errores["puntos_ayllu"] = (
                    "El resultado final no puede quedar empatado."
                )

        if errores:
            raise ValidationError(errores)

    @property
    def tiene_resultado(self):
        return (
            self.puntos_ayllu is not None
            and self.puntos_rival is not None
        )

    def __str__(self):
        return f"{self.categoria} vs. {self.rival} ({self.fecha:%d/%m/%Y})"


class Entrenamiento(models.Model):
    categoria = models.ForeignKey(
        "gestion.Categoria",
        on_delete=models.PROTECT,
        related_name="entrenamientos",
    )
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_termino = models.TimeField()
    recinto = models.CharField(max_length=120)
    plan = models.TextField(blank=True)

    class Meta:
        ordering = ["fecha", "hora_inicio", "categoria__nombre_categoria"]
        constraints = [
            models.UniqueConstraint(
                fields=["categoria", "fecha", "hora_inicio"],
                name="entrenamiento_categoria_fecha_hora_unico",
                violation_error_message=(
                    "Ya existe un entrenamiento de esta categoría a esa hora."
                ),
            ),
        ]
        verbose_name = "entrenamiento"
        verbose_name_plural = "entrenamientos"

    def clean(self):
        errores = {}

        if self.fecha and self.fecha < timezone.localdate():
            fecha_original = None
            if self.pk:
                fecha_original = (
                    type(self).objects
                    .filter(pk=self.pk)
                    .values_list("fecha", flat=True)
                    .first()
                )
            if fecha_original != self.fecha:
                errores["fecha"] = (
                    "No se pueden planificar entrenamientos en fechas pasadas."
                )

        if (
            self.hora_inicio
            and self.hora_termino
            and self.hora_termino <= self.hora_inicio
        ):
            errores["hora_termino"] = (
                "La hora de término debe ser posterior a la hora de inicio."
            )

        if (
            self.fecha
            and self.hora_inicio
            and self.hora_termino
            and self.recinto.strip()
        ):
            sesiones = type(self).objects.filter(
                fecha=self.fecha,
                recinto__iexact=self.recinto.strip(),
            )
            if self.pk:
                sesiones = sesiones.exclude(pk=self.pk)

            for sesion in sesiones:
                se_cruzan = (
                    self.hora_inicio < sesion.hora_termino
                    and self.hora_termino > sesion.hora_inicio
                )
                if se_cruzan:
                    errores["recinto"] = (
                        "El recinto ya está ocupado en ese horario."
                    )
                    break

        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return f"{self.categoria} - {self.fecha:%d/%m/%Y} ({self.hora_inicio:%H:%M})"


class AsistenciaEntrenamiento(models.Model):
    entrenamiento = models.ForeignKey(
        Entrenamiento,
        on_delete=models.CASCADE,
        related_name="asistencias",
    )
    jugador = models.ForeignKey(
        "gestion.Jugador",
        on_delete=models.PROTECT,
        related_name="asistencias_entrenamiento",
    )
    asistio = models.BooleanField(default=False)

    class Meta:
        ordering = ["jugador__nombre_completo"]
        constraints = [
            models.UniqueConstraint(
                fields=["entrenamiento", "jugador"],
                name="asistencia_entrenamiento_jugador_unica",
                violation_error_message=(
                    "Este jugador ya tiene asistencia registrada."
                ),
            ),
        ]
        verbose_name = "asistencia de entrenamiento"
        verbose_name_plural = "asistencias de entrenamientos"

    def clean(self):
        if (
            self.entrenamiento_id
            and self.jugador_id
            and self.entrenamiento.categoria_id != self.jugador.categoria_id
        ):
            raise ValidationError(
                "El jugador no pertenece a la categoría del entrenamiento."
            )

    def __str__(self):
        estado = "presente" if self.asistio else "ausente"
        return f"{self.jugador} - {self.entrenamiento.fecha:%d/%m/%Y} - {estado}"