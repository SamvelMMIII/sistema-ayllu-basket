from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("pagos", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name="pagowebpay",
            name="estado",
            field=models.CharField(
                choices=[
                    ("pendiente", "Pendiente"),
                    ("aprobado", "Aprobado"),
                    ("rechazado", "Rechazado"),
                    ("cancelado", "Cancelado"),
                    ("revision", "En revisi\u00f3n"),
                    ("error", "Error de inicio"),
                    ("devuelto", "Devuelto"),
                    ("devolucion_revision", "Devoluci\u00f3n en revisi\u00f3n"),
                ],
                default="pendiente",
                max_length=24,
            ),
        ),
        migrations.AddField(
            model_name="pagowebpay",
            name="fecha_devolucion",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="pagowebpay",
            name="tipo_devolucion",
            field=models.CharField(blank=True, max_length=10),
        ),
        migrations.AddField(
            model_name="pagowebpay",
            name="devuelto_por",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="devoluciones_webpay",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]