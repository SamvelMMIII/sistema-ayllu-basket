from django.urls import path
from . import views

app_name = "gestion"

urlpatterns = [
    path("", views.inicio_publico, name="inicio_publico"),
    path("club/categorias/", views.categorias_publicas, name="categorias_publicas"),
    path("inscripcion/solicitar/", views.solicitar_inscripcion, name="solicitar_inscripcion"),
    path("inscripcion/solicitudes/", views.solicitudes_inscripcion, name="solicitudes_inscripcion"),
    path("inscripcion/solicitudes/<int:solicitud_id>/", views.revisar_solicitud, name="revisar_solicitud"),
    path("inscripcion/solicitudes/<int:solicitud_id>/aprobar/", views.aprobar_solicitud, name="aprobar_solicitud"),
    path("inscripcion/solicitudes/<int:solicitud_id>/rechazar/", views.rechazar_solicitud, name="rechazar_solicitud"),
    path("inicio/", views.home, name="home"),
    path("jugadores/", views.jugadores, name="jugadores"),
    path("jugadores/registrar/", views.registrar_jugador, name="registrar_jugador"),
    path("jugadores/<int:jugador_id>/editar/", views.editar_jugador, name="editar_jugador"),
    path("categorias/", views.categorias, name="categorias"),
    path("calendario/", views.calendario, name="calendario"),
    path("pagos/", views.pagos, name="pagos"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("apoderados/", views.apoderados, name="apoderados"),
    path("apoderados/registrar/", views.registrar_apoderado, name="registrar_apoderado"),
    path("categorias/crear/", views.crear_categoria, name="crear_categoria"),
    path("categorias/<int:categoria_id>/", views.categoria_detalle, name="categoria_detalle"),
    path("categorias/<int:categoria_id>/editar/", views.editar_categoria, name="editar_categoria"),
    path("categorias/<int:categoria_id>/eliminar/", views.eliminar_categoria, name="eliminar_categoria"),
    path("apoderados/<int:apoderado_id>/", views.apoderado_detalle, name="apoderado_detalle"),
    path("apoderados/<int:apoderado_id>/editar/", views.editar_apoderado, name="editar_apoderado"),
    path("pagos/<int:mensualidad_id>/registrar/", views.registrar_pago, name="registrar_pago"),
    path("pagos/jugador/<int:jugador_id>/", views.historial_pagos_jugador, name="historial_pagos_jugador"),
    path("pagos/deudores/", views.deudores, name="deudores"),
]