from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("gestion", "0013_historia_club"),
    ]

    operations = [
        migrations.AddField(
            model_name="mensualidad",
            name="fecha_vencimiento",
            field=models.DateField(blank=True, null=True),
        ),
    ]
