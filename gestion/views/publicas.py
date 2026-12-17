from django.shortcuts import redirect, render
from django.utils import timezone

from cuentas import notificaciones as messages

from ..forms import SolicitudInscripcionForm
from ..models import Categoria, HistoriaClub, HitoClub, RAMA_CHOICES


def inicio_publico(request):
    return render(
        request,
        "gestion/publicas/inicio_publico.html",
        {
            "historia": HistoriaClub.objects.first(),
            "hitos": HitoClub.objects.filter(publicado=True),
        },
    )


def categorias_publicas(request):
    categorias = list(
        Categoria.objects.order_by(
            "edad_minima",
            "nombre_categoria",
        )
    )
    grupos_categorias = []
    for rama, nombre in RAMA_CHOICES:
        categorias_rama = [
            categoria
            for categoria in categorias
            if categoria.rama == rama
        ]
        if categorias_rama:
            grupos_categorias.append(
                {
                    "nombre": "Mixtas" if rama == "mixta" else nombre,
                    "categorias": categorias_rama,
                }
            )

    return render(
        request,
        "gestion/publicas/categorias_publicas.html",
        {
            "grupos_categorias": grupos_categorias,
            "temporada": timezone.localdate().year,
        },
    )


def solicitar_inscripcion(request):
    form = SolicitudInscripcionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "La preinscripción fue enviada. El equipo administrativo se pondrá en contacto para coordinar una entrevista.",
        )
        return redirect("gestion:solicitar_inscripcion")

    return render(
        request,
        "gestion/inscripciones/solicitar_inscripcion.html",
        {"form": form},
    )