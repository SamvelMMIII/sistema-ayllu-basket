import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Temporada",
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
                ("nombre", models.CharField(max_length=50, unique=True)),
                ("fecha_inicio", models.DateField()),
                ("fecha_fin", models.DateField()),
            ],
            options={
                "ordering": ["-fecha_inicio", "nombre"],
                "verbose_name": "temporada",
                "verbose_name_plural": "temporadas",
            },
        ),
        migrations.CreateModel(
            name="Liga",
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
                ("nombre", models.CharField(max_length=100)),
                ("organizador", models.CharField(blank=True, max_length=100)),
                (
                    "temporada",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ligas",
                        to="deportiva.temporada",
                    ),
                ),
            ],
            options={
                "ordering": ["-temporada__fecha_inicio", "nombre"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("nombre", "temporada"),
                        name="liga_nombre_temporada_unico",
                    ),
                ],
                "verbose_name": "liga",
                "verbose_name_plural": "ligas",
            },
        ),
    ]