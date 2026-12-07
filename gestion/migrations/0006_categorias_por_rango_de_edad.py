from django.db import migrations, models


CATEGORIAS_INICIALES = (
    ("U9 / Pre-Mini", "mixta", 6, 9),
    ("U11 / Mini", "mixta", 10, 11),
    ("U13 Damas", "damas", 12, 13),
    ("U13 Varones", "varones", 12, 13),
    ("U15 Damas", "damas", 14, 15),
    ("U15 Varones", "varones", 14, 15),
    ("U17 Damas", "damas", 16, 17),
    ("U17 Varones", "varones", 16, 17),
    ("U21 Varones", "varones", 18, 21),
    ("U23 Varones", "varones", 22, 23),
    ("Damas TC", "damas", 18, None),
    ("Varones TC", "varones", 18, None),
)


def actualizar_categorias(apps, schema_editor):
    Categoria = apps.get_model("gestion", "Categoria")
    base = 2026

    for categoria in Categoria.objects.all():
        if categoria.nombre_categoria in ("Damas TC", "Varones TC"):
            categoria.edad_minima = 18
            categoria.edad_maxima = None
        else:
            categoria.edad_minima = base - categoria.anio_fin
            categoria.edad_maxima = base - categoria.anio_inicio
        categoria.save(update_fields=["edad_minima", "edad_maxima"])

    for nombre, rama, edad_minima, edad_maxima in CATEGORIAS_INICIALES:
        anio_inicio = 1900 if edad_maxima is None else base - edad_maxima
        anio_fin = base - edad_minima
        Categoria.objects.update_or_create(
            nombre_categoria=nombre,
            defaults={
                "rama": rama,
                "edad_minima": edad_minima,
                "edad_maxima": edad_maxima,
                "anio_inicio": anio_inicio,
                "anio_fin": anio_fin,
            },
        )


def revertir_categorias(apps, schema_editor):
    Categoria = apps.get_model("gestion", "Categoria")
    for categoria in Categoria.objects.all():
        categoria.anio_inicio = (
            1900 if categoria.edad_maxima is None else 2026 - categoria.edad_maxima
        )
        categoria.anio_fin = 2026 - categoria.edad_minima
        categoria.save(update_fields=["anio_inicio", "anio_fin"])


class Migration(migrations.Migration):
    dependencies = [
        ("gestion", "0005_agregar_rama"),
    ]

    operations = [
        migrations.AddField(
            model_name="categoria",
            name="edad_minima",
            field=models.PositiveSmallIntegerField(null=True),
        ),
        migrations.AddField(
            model_name="categoria",
            name="edad_maxima",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.RunPython(actualizar_categorias, revertir_categorias),
        migrations.AlterField(
            model_name="categoria",
            name="edad_minima",
            field=models.PositiveSmallIntegerField(),
        ),
        migrations.RemoveField(
            model_name="categoria",
            name="anio_inicio",
        ),
        migrations.RemoveField(
            model_name="categoria",
            name="anio_fin",
        ),
    ]