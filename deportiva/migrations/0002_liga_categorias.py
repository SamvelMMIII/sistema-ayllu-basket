from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("deportiva", "0001_initial"),
        ("gestion", "0007_nombre_categoria_unico"),
    ]

    operations = [
        migrations.AddField(
            model_name="liga",
            name="categorias",
            field=models.ManyToManyField(
                blank=True,
                related_name="ligas",
                to="gestion.categoria",
            ),
        ),
    ]