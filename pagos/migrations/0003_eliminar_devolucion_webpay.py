from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pagos", "0002_devolucion_webpay"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveField(
            model_name="pagowebpay",
            name="fecha_devolucion",
        ),
        migrations.RemoveField(
            model_name="pagowebpay",
            name="tipo_devolucion",
        ),
        migrations.RemoveField(
            model_name="pagowebpay",
            name="devuelto_por",
        ),
    ]
