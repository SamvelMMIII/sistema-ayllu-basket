from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("gestion", "0011_correo_contacto_jugador"),
    ]

    operations = [
        migrations.AddField(
            model_name="solicitudinscripcion",
            name="fecha_entrevista",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="solicitudinscripcion",
            name="estado",
            field=models.CharField(
                choices=[
                    ("pendiente", "Preinscripción pendiente"),
                    ("entrevista_programada", "Entrevista programada"),
                    ("entrevista_realizada", "Entrevista realizada"),
                    ("aprobada", "Aprobada"),
                    ("rechazada", "Rechazada"),
                ],
                default="pendiente",
                max_length=25,
            ),
        ),
    ]