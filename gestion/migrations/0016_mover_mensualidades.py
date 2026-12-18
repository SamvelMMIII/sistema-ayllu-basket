from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("gestion", "0015_datos_salud_jugador"),
        ("pagos", "0001_initial"),
    ]

    operations = [
        migrations.DeleteModel(name="Mensualidad"),
    ]
