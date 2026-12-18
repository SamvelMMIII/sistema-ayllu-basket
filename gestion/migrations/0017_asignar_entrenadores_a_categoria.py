from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("cuentas", "0004_guardar_notificaciones"),
        ("gestion", "0016_mover_mensualidades"),
    ]

    operations = [
        migrations.AddField(
            model_name="categoria",
            name="entrenadores",
            field=models.ManyToManyField(
                blank=True,
                related_name="categorias_a_cargo",
                to="cuentas.perfilusuario",
            ),
        ),
    ]
