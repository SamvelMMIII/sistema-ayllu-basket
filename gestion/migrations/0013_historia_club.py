from django.db import migrations, models


def agregar_hitos_iniciales(apps, schema_editor):
    HistoriaClub = apps.get_model("gestion", "HistoriaClub")
    HitoClub = apps.get_model("gestion", "HitoClub")

    HistoriaClub.objects.get_or_create(
        pk=1,
        defaults={
            "titulo": "Una historia en equipo",
            "introduccion": (
                "Ayllu Basket es un club formativo y competitivo de Arica. "
                "Su nombre alude al ayllu, comunidad y trabajo colectivo, "
                "una idea presente en su vínculo con deportistas y familias."
            ),
        },
    )

    hitos = [
        (
            "Formación desde la comunidad",
            "En 2016 nació Ayllu Basket para acercar el básquetbol a niñas, niños, jóvenes y adultos, con un trabajo centrado en la formación y la participación de las familias.",
        ),
        (
            "Un torneo internacional en Arica",
            "En 2018, junto al municipio, Ayllu Basket participó en la realización de un campeonato que reunió delegaciones de Arica, Iquique, Antofagasta y Santa Cruz, Bolivia.",
        ),
        (
            "Un espacio propio",
            "La apertura de su cancha en Ramón Ahumada 719, esquina Miguel Squella, sector Guañacagua, marcó una nueva etapa para el club.",
        ),
        (
            "Un proyecto que sigue creciendo",
            "El club ha ampliado su participación en el básquetbol local con series formativas y adultas, y hoy reúne a más de cien deportistas.",
        ),
        (
            "Campeones invictos en Copa Machine",
            "En 2026, las categorías U13 y U15 terminaron invictas y se coronaron campeonas del torneo.",
        ),
        (
            "Presencia en el Torneo Manuel Stay",
            "En 2026, Ayllu Basket compitió en la segunda edición del torneo con sus divisiones U13, U15 y U21.",
        ),
        (
            "Un paso a la competencia nacional",
            "En 2026, Ayllu Basket se convirtió en el primer club de Arica en disputar la Liga de Desarrollo U21 de FebaChile, integrando el Grupo A y enfrentando a equipos de distintas ciudades.",
        ),
    ]
    for orden, (titulo, descripcion) in enumerate(hitos, start=1):
        HitoClub.objects.get_or_create(
            titulo=titulo,
            defaults={
                "descripcion": descripcion,
                "orden": orden,
                "publicado": True,
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ("gestion", "0012_cita_entrevista"),
    ]

    operations = [
        migrations.CreateModel(
            name="HistoriaClub",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("titulo", models.CharField(max_length=120)),
                ("introduccion", models.TextField()),
            ],
            options={
                "verbose_name": "historia del club",
                "verbose_name_plural": "historia del club",
            },
        ),
        migrations.CreateModel(
            name="HitoClub",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("titulo", models.CharField(max_length=150)),
                ("descripcion", models.TextField()),
                ("orden", models.PositiveSmallIntegerField(default=0)),
                ("publicado", models.BooleanField(default=True)),
            ],
            options={
                "ordering": ["orden", "pk"],
                "verbose_name": "hito del club",
                "verbose_name_plural": "hitos del club",
            },
        ),
        migrations.RunPython(agregar_hitos_iniciales, migrations.RunPython.noop),
    ]