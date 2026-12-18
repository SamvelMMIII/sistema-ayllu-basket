from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("gestion", "0015_datos_salud_jugador"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Mensualidad",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "mes",
                    models.PositiveSmallIntegerField(
                        choices=[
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
                        ]
                    ),
                ),
                ("anio", models.PositiveIntegerField()),
                (
                    "monto",
                    models.DecimalField(
                        blank=True,
                        decimal_places=0,
                        max_digits=10,
                        null=True,
                    ),
                ),
                ("fecha_vencimiento", models.DateField(blank=True, null=True)),
                ("esta_pagada", models.BooleanField(default=False)),
                ("fecha_pago", models.DateTimeField(blank=True, null=True)),
                (
                    "medio_pago",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("efectivo", "Efectivo"),
                            ("transferencia", "Transferencia"),
                            ("debito", "Débito"),
                            ("credito", "Crédito"),
                            ("webpay", "Webpay Plus"),
                        ],
                        max_length=20,
                        null=True,
                    ),
                ),
                (
                    "jugador",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        to="gestion.jugador",
                    ),
                ),
                (
                    "registrado_por",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-anio", "-mes", "jugador__nombre_completo"],
                "unique_together": {("jugador", "mes", "anio")},
            },
        ),
        migrations.CreateModel(
            name="PagoWebpay",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("orden_compra", models.CharField(max_length=26, unique=True)),
                ("sesion_id", models.CharField(max_length=60, unique=True)),
                ("token", models.CharField(blank=True, db_index=True, max_length=64)),
                ("url_webpay", models.URLField(blank=True, max_length=500)),
                ("monto", models.DecimalField(decimal_places=0, max_digits=10)),
                (
                    "estado",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("aprobado", "Aprobado"),
                            ("rechazado", "Rechazado"),
                            ("cancelado", "Cancelado"),
                            ("revision", "En revisión"),
                            ("error", "Error de inicio"),
                        ],
                        default="pendiente",
                        max_length=12,
                    ),
                ),
                ("codigo_autorizacion", models.CharField(blank=True, max_length=20)),
                ("fecha_creacion", models.DateTimeField(auto_now_add=True)),
                ("fecha_confirmacion", models.DateTimeField(blank=True, null=True)),
                (
                    "mensualidad",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="intentos_webpay",
                        to="pagos.mensualidad",
                    ),
                ),
                (
                    "usuario",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="pagos_webpay",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["-fecha_creacion"]},
        ),
    ]