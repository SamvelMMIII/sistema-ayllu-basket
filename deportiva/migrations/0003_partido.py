import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("deportiva", "0002_liga_categorias"),
        ("gestion", "0007_nombre_categoria_unico"),
    ]

    operations = [
        migrations.CreateModel(
            name="Partido",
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
                ("rival", models.CharField(max_length=100)),
                ("fecha", models.DateField()),
                ("hora", models.TimeField()),
                ("recinto", models.CharField(max_length=120)),
                (
                    "categoria",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="partidos",
                        to="gestion.categoria",
                    ),
                ),
                (
                    "liga",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="partidos",
                        to="deportiva.liga",
                    ),
                ),
            ],
            options={
                "ordering": ["fecha", "hora", "categoria__nombre_categoria"],
                "verbose_name": "partido",
                "verbose_name_plural": "partidos",
            },
        ),
    ]