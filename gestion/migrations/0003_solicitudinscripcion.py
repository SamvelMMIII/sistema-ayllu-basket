from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("gestion", "0002_alter_jugador_apoderado"),
    ]

    operations = [
        migrations.CreateModel(
            name="SolicitudInscripcion",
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
                ("nombre_jugador", models.CharField(max_length=150)),
                ("rut_jugador", models.CharField(max_length=15)),
                ("fecha_nacimiento", models.DateField()),
                ("correo_contacto", models.EmailField(max_length=254)),
                ("nombre_apoderado", models.CharField(blank=True, max_length=150)),
                ("rut_apoderado", models.CharField(blank=True, max_length=15)),
                ("telefono_apoderado", models.CharField(blank=True, max_length=20)),
                (
                    "estado",
                    models.CharField(
                        choices=[
                            ("pendiente", "Pendiente"),
                            ("aprobada", "Aprobada"),
                            ("rechazada", "Rechazada"),
                        ],
                        default="pendiente",
                        max_length=10,
                    ),
                ),
                ("fecha_solicitud", models.DateTimeField(auto_now_add=True)),
                ("motivo_rechazo", models.TextField(blank=True)),
            ],
            options={
                "ordering": ["-fecha_solicitud"],
                "verbose_name": "solicitud de inscripción",
                "verbose_name_plural": "solicitudes de inscripción",
            },
        ),
    ]
