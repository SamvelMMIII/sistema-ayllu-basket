from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from cuentas.permisos import roles_requeridos

from .forms import (
    ActualizarJugadorForm,
    ApoderadoForm,
    JugadorForm,
    RechazoSolicitudForm,
    SolicitudInscripcionForm,
    normalizar_rut,
    CategoriaForm
)
from .models import Apoderado, Categoria, Jugador, SolicitudInscripcion


def _es_menor_de_edad(fecha_nacimiento):
    hoy = timezone.localdate()
    edad = hoy.year - fecha_nacimiento.year - (
        (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day)
    )
    return edad < 18


def _buscar_por_rut(modelo, campo, rut):
    for registro in modelo.objects.all():
        try:
            if normalizar_rut(getattr(registro, campo)) == rut:
                return registro
        except ValidationError:
            continue
    return None


def _notificar_revision(request, solicitud, asunto, mensaje):
    enviado = send_mail(
        asunto,
        mensaje,
        settings.DEFAULT_FROM_EMAIL,
        [solicitud.correo_contacto],
        fail_silently=True,
    )
    if not enviado:
        messages.warning(
            request,
            "La decisión quedó guardada, pero no se pudo enviar el correo.",
        )


def _mostrar_revision(request, solicitud, form_rechazo):
    return render(
        request,
        "gestion/revisar_solicitud.html",
        {
            "solicitud": solicitud,
            "form_rechazo": form_rechazo,
            "es_menor": _es_menor_de_edad(solicitud.fecha_nacimiento),
        },
    )


@roles_requeridos("secretaria")
def solicitudes_inscripcion(request):
    solicitudes = SolicitudInscripcion.objects.filter(
        estado=SolicitudInscripcion.Estado.PENDIENTE
    )
    return render(
        request,
        "gestion/solicitudes_inscripcion.html",
        {"solicitudes": solicitudes},
    )


@roles_requeridos("secretaria")
def revisar_solicitud(request, solicitud_id):
    solicitud = get_object_or_404(SolicitudInscripcion, pk=solicitud_id)
    return _mostrar_revision(
        request,
        solicitud,
        RechazoSolicitudForm(),
    )


@roles_requeridos("secretaria")
@require_POST
def aprobar_solicitud(request, solicitud_id):
    try:
        with transaction.atomic():
            solicitud = get_object_or_404(
                SolicitudInscripcion.objects.select_for_update(),
                pk=solicitud_id,
            )
            if solicitud.estado != SolicitudInscripcion.Estado.PENDIENTE:
                messages.warning(
                    request,
                    "Esta solicitud ya fue revisada.",
                )
                return redirect("gestion:solicitudes_inscripcion")

            jugador_existente = _buscar_por_rut(
                Jugador,
                "rut_jugador",
                solicitud.rut_jugador,
            )
            if jugador_existente:
                messages.error(
                    request,
                    "Ya existe un jugador registrado con ese RUT.",
                )
                return redirect(
                    "gestion:revisar_solicitud",
                    solicitud_id=solicitud.pk,
                )

            anio = solicitud.fecha_nacimiento.year
            categoria = Categoria.objects.filter(
                anio_inicio__lte=anio,
                anio_fin__gte=anio,
            ).order_by("nombre_categoria").first()
            if not categoria:
                messages.error(
                    request,
                    "No hay una categoría configurada para el año de nacimiento.",
                )
                return redirect(
                    "gestion:revisar_solicitud",
                    solicitud_id=solicitud.pk,
                )

            apoderado = None
            if _es_menor_de_edad(solicitud.fecha_nacimiento):
                if not all(
                    (
                        solicitud.nombre_apoderado,
                        solicitud.rut_apoderado,
                        solicitud.telefono_apoderado,
                    )
                ):
                    messages.error(
                        request,
                        "La solicitud no contiene todos los datos del apoderado.",
                    )
                    return redirect(
                        "gestion:revisar_solicitud",
                        solicitud_id=solicitud.pk,
                    )

                apoderado = _buscar_por_rut(
                    Apoderado,
                    "rut_apoderado",
                    solicitud.rut_apoderado,
                )
                if not apoderado:
                    apoderado = Apoderado.objects.create(
                        nombre_completo=solicitud.nombre_apoderado,
                        rut_apoderado=solicitud.rut_apoderado,
                        telefono=solicitud.telefono_apoderado,
                        correo=solicitud.correo_contacto,
                    )

            Jugador.objects.create(
                nombre_completo=solicitud.nombre_jugador,
                rut_jugador=solicitud.rut_jugador,
                fecha_nacimiento=solicitud.fecha_nacimiento,
                categoria=categoria,
                apoderado=apoderado,
            )
            solicitud.estado = SolicitudInscripcion.Estado.APROBADA
            solicitud.revisado_por = request.user
            solicitud.fecha_revision = timezone.now()
            solicitud.save(
                update_fields=[
                    "estado",
                    "revisado_por",
                    "fecha_revision",
                ]
            )
    except IntegrityError:
        messages.error(
            request,
            "No se pudo aprobar la solicitud porque ya existe un registro con esos datos.",
        )
        return redirect(
            "gestion:revisar_solicitud",
            solicitud_id=solicitud_id,
        )

    messages.success(
        request,
        "La solicitud fue aprobada y el jugador quedó registrado.",
    )
    _notificar_revision(
        request,
        solicitud,
        "Solicitud de inscripción aprobada",
        (
            f"La solicitud de inscripción de {solicitud.nombre_jugador} "
            "fue aprobada. El club te contactará para continuar con la "
            "activación de la cuenta."
        ),
    )
    return redirect("gestion:solicitudes_inscripcion")


@roles_requeridos("secretaria")
@require_POST
def rechazar_solicitud(request, solicitud_id):
    solicitud = get_object_or_404(SolicitudInscripcion, pk=solicitud_id)
    if solicitud.estado != SolicitudInscripcion.Estado.PENDIENTE:
        messages.warning(request, "Esta solicitud ya fue revisada.")
        return redirect("gestion:solicitudes_inscripcion")

    form = RechazoSolicitudForm(request.POST)
    if not form.is_valid():
        return _mostrar_revision(request, solicitud, form)

    solicitud.estado = SolicitudInscripcion.Estado.RECHAZADA
    solicitud.motivo_rechazo = form.cleaned_data["motivo_rechazo"]
    solicitud.revisado_por = request.user
    solicitud.fecha_revision = timezone.now()
    solicitud.save(
        update_fields=[
            "estado",
            "motivo_rechazo",
            "revisado_por",
            "fecha_revision",
        ]
    )

    messages.success(request, "La solicitud fue rechazada.")
    _notificar_revision(
        request,
        solicitud,
        "Solicitud de inscripción rechazada",
        (
            f"La solicitud de inscripción de {solicitud.nombre_jugador} "
            "fue rechazada por el siguiente motivo:\n\n"
            f"{solicitud.motivo_rechazo}"
        ),
    )
    return redirect("gestion:solicitudes_inscripcion")


def acceso(request):
    return redirect("cuentas:login")


def solicitar_inscripcion(request):
    form = SolicitudInscripcionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "La solicitud fue enviada y quedó pendiente de revisión.",
        )
        return redirect("gestion:solicitar_inscripcion")

    return render(
        request,
        "gestion/solicitar_inscripcion.html",
        {"form": form},
    )


@roles_requeridos("tesorera", "secretaria")
def jugadores(request):
    query = request.GET.get('q', '').strip()
    categoria_id = request.GET.get('categoria', '').strip()

    lista_jugadores = Jugador.objects.select_related('categoria', 'apoderado').order_by('nombre_completo')
    if query:
        lista_jugadores = lista_jugadores.filter(
            Q(nombre_completo__icontains=query)
            | Q(rut_jugador__icontains=query)
            | Q(apoderado__nombre_completo__icontains=query)
            | Q(apoderado__rut_apoderado__icontains=query)
            | Q(categoria__nombre_categoria__icontains=query)
        )

    categoria_seleccionada = None
    if categoria_id.isdigit():
        categoria_seleccionada = int(categoria_id)
    elif categoria_id:
        categoria = Categoria.objects.filter(nombre_categoria__iexact=categoria_id).first()
        categoria_seleccionada = categoria.pk if categoria else None
        categoria_id = str(categoria_seleccionada) if categoria else ''
    if categoria_seleccionada:
        lista_jugadores = lista_jugadores.filter(categoria_id=categoria_seleccionada)

    return render(request, "gestion/jugadores.html", {
        'jugadores': lista_jugadores,
        'categorias': Categoria.objects.order_by('nombre_categoria'),
        'query': query,
        'categoria_id': categoria_id,
        'categoria_seleccionada': categoria_seleccionada,
        'total_jugadores': Jugador.objects.count(),
    })


@roles_requeridos("tesorera", "secretaria")
def registrar_jugador(request):
    if request.method == 'POST':
        form = JugadorForm(request.POST)
        if form.is_valid():
            jugador = form.save(commit=False)
            anio = jugador.fecha_nacimiento.year
            categoria = Categoria.objects.filter(
                anio_inicio__lte=anio,
                anio_fin__gte=anio
            ).order_by('nombre_categoria').first()
            if categoria:
                jugador.categoria = categoria
                jugador.save()
                messages.success(request, 'El jugador fue inscrito correctamente.')
                return redirect('gestion:jugadores')
            form.add_error('fecha_nacimiento', 'No hay una categoría configurada para el año de nacimiento ingresado.')
    else:
        form = JugadorForm()
    return render(request, "gestion/registrar_jugador.html", {'form': form})


@roles_requeridos("tesorera", "secretaria")
def editar_jugador(request, jugador_id):
    jugador = get_object_or_404(
        Jugador.objects.select_related('categoria', 'apoderado'),
        pk=jugador_id,
    )
    if request.method == 'POST':
        form = ActualizarJugadorForm(request.POST, instance=jugador)
        if form.is_valid():
            form.save()
            messages.success(request, f'Los datos de {jugador.nombre_completo} fueron actualizados.')
            return redirect('gestion:jugadores')
    else:
        form = ActualizarJugadorForm(instance=jugador)

    return render(request, 'gestion/editar_jugador.html', {
        'form': form,
        'jugador': jugador,
    })


@roles_requeridos("tesorera", "secretaria")
def apoderados(request):
    lista = Apoderado.objects.all().order_by('nombre_completo')
    return render(request, "gestion/apoderados.html", {'apoderados': lista})


@roles_requeridos("tesorera", "secretaria")
def registrar_apoderado(request):
    if request.method == 'POST':
        form = ApoderadoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'El apoderado fue registrado correctamente.')
            return redirect('gestion:apoderados')
    else:
        form = ApoderadoForm()
    return render(request, "gestion/registrar_apoderado.html", {'form': form})

@roles_requeridos("tesorera", "secretaria")
def apoderado_detalle(request, apoderado_id):
    apoderado = get_object_or_404(Apoderado, pk=apoderado_id)
    jugadores_lista = (
        apoderado.jugador_set
        .select_related("categoria")
        .order_by("nombre_completo")
    )
    return render(request, "gestion/apoderado_detalle.html", {
        "apoderado": apoderado,
        "jugadores": jugadores_lista,
        "total_jugadores": jugadores_lista.count(),
    })

@roles_requeridos("tesorera", "secretaria")
def editar_apoderado(request, apoderado_id):
    apoderado = get_object_or_404(Apoderado, pk=apoderado_id)
    if request.method == 'POST':
        form = ApoderadoForm(request.POST, instance=apoderado)
        if form.is_valid():
            form.save()
            messages.success(request, f'El apoderado {apoderado.nombre_completo} fue actualizado.')
            return redirect('gestion:apoderado_detalle', apoderado_id=apoderado.pk)
    else:
        form = ApoderadoForm(instance=apoderado)

    return render(request, "gestion/registrar_apoderado.html", {'form': form})


@login_required(login_url="cuentas:login")
def home(request):
    return render(request, "gestion/home.html")


@login_required(login_url="cuentas:login")
def categorias(request):
    return render(request, "gestion/categorias.html")


@login_required(login_url="cuentas:login")
def calendario(request):
    return render(request, "gestion/calendario.html")


@login_required(login_url="cuentas:login")
def pagos(request):
    return render(request, "gestion/pagos.html")


@staff_member_required
def usuarios(request):
    return redirect("admin:cuentas_perfilusuario_changelist")

@roles_requeridos("tesorera", "secretaria")
def crear_categoria(request):
    if request.method == 'POST':
        form = CategoriaForm(request.POST)
        if form.is_valid():
            categoria = form.save()
            messages.success(request, f'La categoría {categoria.nombre_categoria} fue creada.')
            return redirect('gestion:categorias')
    else:
        form = CategoriaForm()

    return render(request, 'gestion/categoria/categoria_form.html', {'form': form})


@roles_requeridos("tesorera", "secretaria")
def editar_categoria(request, categoria_id):
    categoria = get_object_or_404(Categoria, pk=categoria_id)
    if request.method == 'POST':
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            form.save()
            messages.success(request, f'La categoría {categoria.nombre_categoria} fue actualizada.')
            return redirect('gestion:categoria_detalle', categoria_id=categoria.pk)
    else:
        form = CategoriaForm(instance=categoria)

    return render(request, 'gestion/categoria/categoria_form.html', {'form': form})

@login_required(login_url="cuentas:login")
def categorias(request):
    lista = Categoria.objects.order_by("anio_inicio", "nombre_categoria")
    return render(request, "gestion/categoria/categorias.html", {
        "categorias": lista,
        "total_categorias": lista.count(),
        "total_jugadores": Jugador.objects.count(),
    })

@login_required(login_url="cuentas:login")
def categoria_detalle(request, categoria_id):
    categoria = get_object_or_404(Categoria, pk=categoria_id)
    jugadores_lista = (
        categoria.jugador_set
        .select_related("apoderado")
        .order_by("nombre_completo")
    )
    return render(request, "gestion/categoria/categoria_detalle.html", {
        "categoria": categoria,
        "jugadores": jugadores_lista,
        "total_jugadores": jugadores_lista.count(),
    })
