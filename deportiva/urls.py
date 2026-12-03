from django.urls import path
from . import views

app_name = "deportiva"

urlpatterns = [
    path("ligas/", views.ligas, name="ligas"),
    path("ligas/crear/", views.crear_liga, name="crear_liga"),
    path("ligas/<int:liga_id>/nomina/", views.nomina_liga, name="nomina_liga"),
    path("ligas/<int:liga_id>/editar/", views.editar_liga, name="editar_liga"),
    path("ligas/<int:liga_id>/eliminar/", views.eliminar_liga, name="eliminar_liga"),
    path("temporadas/crear/", views.crear_temporada, name="crear_temporada"),
    path("temporadas/<int:temporada_id>/editar/", views.editar_temporada, name="editar_temporada"),
    path("temporadas/<int:temporada_id>/eliminar/", views.eliminar_temporada, name="eliminar_temporada"),
]