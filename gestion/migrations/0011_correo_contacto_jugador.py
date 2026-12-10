from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("gestion", "0010_telefono_jugador_y_solicitud"),
    ]

    operations = [
        migrations.AddField(
            model_name="jugador",
            name="correo_contacto",
            field=models.EmailField(blank=True, max_length=254),
        ),
    ]