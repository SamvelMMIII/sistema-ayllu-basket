from django.urls import path

from .views.entrenamientos import (
    crear_entrenamiento,
    editar_entrenamiento,
    eliminar_entrenamiento,
    entrenamientos,
    historial_asistencia,
    mi_asistencia,
    registrar_asistencia,
)
from .views.ligas import (
    crear_liga,
    crear_temporada,
    editar_liga,
    editar_temporada,
    eliminar_liga,
    eliminar_temporada,
    ligas,
    nomina_liga,
)
from .views.partidos import (
    partidos_liga,
    posiciones_liga,
    registrar_resultado,
    crear_partido,
    editar_partido,
    eliminar_partido,
)

app_name = "deportiva"

urlpatterns = [
    path("entrenamientos/", entrenamientos, name="entrenamientos"),
    path("entrenamientos/asistencias/", historial_asistencia, name="historial_asistencia"),
    path("mi-cuenta/asistencia/", mi_asistencia, name="mi_asistencia"),
    path("entrenamientos/crear/", crear_entrenamiento, name="crear_entrenamiento"),
    path("entrenamientos/<int:entrenamiento_id>/asistencia/", registrar_asistencia, name="registrar_asistencia"),
    path("entrenamientos/<int:entrenamiento_id>/editar/", editar_entrenamiento, name="editar_entrenamiento"),
    path("entrenamientos/<int:entrenamiento_id>/eliminar/", eliminar_entrenamiento, name="eliminar_entrenamiento"),
    path("ligas/", ligas, name="ligas"),
    path("ligas/crear/", crear_liga, name="crear_liga"),
    path("ligas/<int:liga_id>/nomina/", nomina_liga, name="nomina_liga"),
    path("ligas/<int:liga_id>/partidos/", partidos_liga, name="partidos_liga"),
    path("ligas/<int:liga_id>/posiciones/", posiciones_liga, name="posiciones_liga"),
    path("ligas/<int:liga_id>/partidos/<int:partido_id>/resultado/", registrar_resultado, name="registrar_resultado"),
    path("ligas/<int:liga_id>/partidos/crear/", crear_partido, name="crear_partido"),
    path("ligas/<int:liga_id>/partidos/<int:partido_id>/editar/", editar_partido, name="editar_partido"),
    path("ligas/<int:liga_id>/partidos/<int:partido_id>/eliminar/", eliminar_partido, name="eliminar_partido"),
    path("ligas/<int:liga_id>/editar/", editar_liga, name="editar_liga"),
    path("ligas/<int:liga_id>/eliminar/", eliminar_liga, name="eliminar_liga"),
    path("temporadas/crear/", crear_temporada, name="crear_temporada"),
    path("temporadas/<int:temporada_id>/editar/", editar_temporada, name="editar_temporada"),
    path("temporadas/<int:temporada_id>/eliminar/", eliminar_temporada, name="eliminar_temporada"),
]