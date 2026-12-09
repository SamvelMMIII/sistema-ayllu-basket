from django.urls import path
from . import views

app_name = "deportiva"

urlpatterns = [
    path("entrenamientos/", views.entrenamientos, name="entrenamientos"),
    path("entrenamientos/asistencias/", views.historial_asistencia, name="historial_asistencia"),
    path("entrenamientos/crear/", views.crear_entrenamiento, name="crear_entrenamiento"),
    path("entrenamientos/<int:entrenamiento_id>/asistencia/", views.registrar_asistencia, name="registrar_asistencia"),
    path("entrenamientos/<int:entrenamiento_id>/editar/", views.editar_entrenamiento, name="editar_entrenamiento"),
    path("entrenamientos/<int:entrenamiento_id>/eliminar/", views.eliminar_entrenamiento, name="eliminar_entrenamiento"),
    path("ligas/", views.ligas, name="ligas"),
    path("ligas/crear/", views.crear_liga, name="crear_liga"),
    path("ligas/<int:liga_id>/nomina/", views.nomina_liga, name="nomina_liga"),
    path("ligas/<int:liga_id>/partidos/", views.partidos_liga, name="partidos_liga"),
    path("ligas/<int:liga_id>/posiciones/", views.posiciones_liga, name="posiciones_liga"),
    path("ligas/<int:liga_id>/partidos/<int:partido_id>/resultado/", views.registrar_resultado, name="registrar_resultado"),
    path("ligas/<int:liga_id>/partidos/crear/", views.crear_partido, name="crear_partido"),
    path("ligas/<int:liga_id>/partidos/<int:partido_id>/editar/", views.editar_partido, name="editar_partido"),
    path("ligas/<int:liga_id>/partidos/<int:partido_id>/eliminar/", views.eliminar_partido, name="eliminar_partido"),
    path("ligas/<int:liga_id>/editar/", views.editar_liga, name="editar_liga"),
    path("ligas/<int:liga_id>/eliminar/", views.eliminar_liga, name="eliminar_liga"),
    path("temporadas/crear/", views.crear_temporada, name="crear_temporada"),
    path("temporadas/<int:temporada_id>/editar/", views.editar_temporada, name="editar_temporada"),
    path("temporadas/<int:temporada_id>/eliminar/", views.eliminar_temporada, name="eliminar_temporada"),
]