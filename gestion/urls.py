from django.urls import path

from .views.categorias import (
    asignar_entrenador,
    categorias,
    categoria_detalle,
    crear_categoria,
    editar_categoria,
    eliminar_categoria,
)
from .views.historia import (
    crear_hito,
    editar_historia_club,
    editar_hito,
    eliminar_hito,
    hitos_club,
)
from .views.inscripciones import (
    aprobar_solicitud,
    marcar_entrevista_realizada,
    programar_entrevista,
    rechazar_solicitud,
    revisar_solicitud,
    solicitudes_inscripcion,
)
from .views.pagos import (
    deudores,
    historial_pagos_jugador,
    mis_pagos,
    pagos,
    registrar_pago,
)
from .views.personas import (
    apoderado_detalle,
    apoderados,
    editar_apoderado,
    editar_jugador,
    jugadores,
    registrar_apoderado,
    registrar_jugador,
)
from .views.portal import calendario, home, usuarios
from .views.publicas import (
    categorias_publicas,
    inicio_publico,
    solicitar_inscripcion,
)

app_name = "gestion"

urlpatterns = [
    path("", inicio_publico, name="inicio_publico"),
    path("club/categorias/", categorias_publicas, name="categorias_publicas"),
    path("inscripcion/solicitar/", solicitar_inscripcion, name="solicitar_inscripcion"),
    path("inscripcion/solicitudes/", solicitudes_inscripcion, name="solicitudes_inscripcion"),
    path("inscripcion/solicitudes/<int:solicitud_id>/", revisar_solicitud, name="revisar_solicitud"),
    path("inscripcion/solicitudes/<int:solicitud_id>/entrevista/", programar_entrevista, name="programar_entrevista"),
    path("inscripcion/solicitudes/<int:solicitud_id>/entrevista/realizada/", marcar_entrevista_realizada, name="marcar_entrevista_realizada"),
    path("inscripcion/solicitudes/<int:solicitud_id>/aprobar/", aprobar_solicitud, name="aprobar_solicitud"),
    path("inscripcion/solicitudes/<int:solicitud_id>/rechazar/", rechazar_solicitud, name="rechazar_solicitud"),
    path("historia/", hitos_club, name="hitos_club"),
    path("historia/presentacion/", editar_historia_club, name="editar_historia_club"),
    path("historia/hitos/crear/", crear_hito, name="crear_hito"),
    path("historia/hitos/<int:hito_id>/editar/", editar_hito, name="editar_hito"),
    path("historia/hitos/<int:hito_id>/eliminar/", eliminar_hito, name="eliminar_hito"),
    path("inicio/", home, name="home"),
    path("jugadores/", jugadores, name="jugadores"),
    path("jugadores/registrar/", registrar_jugador, name="registrar_jugador"),
    path("jugadores/<int:jugador_id>/editar/", editar_jugador, name="editar_jugador"),
    path("categorias/", categorias, name="categorias"),
    path("categorias/asignar-entrenador/", asignar_entrenador, name="asignar_entrenador"),
    path("calendario/", calendario, name="calendario"),
    path("pagos/", pagos, name="pagos"),
    path("mi-cuenta/pagos/", mis_pagos, name="mis_pagos"),
    path("usuarios/", usuarios, name="usuarios"),
    path("apoderados/", apoderados, name="apoderados"),
    path("apoderados/registrar/", registrar_apoderado, name="registrar_apoderado"),
    path("categorias/crear/", crear_categoria, name="crear_categoria"),
    path("categorias/<int:categoria_id>/", categoria_detalle, name="categoria_detalle"),
    path("categorias/<int:categoria_id>/editar/", editar_categoria, name="editar_categoria"),
    path("categorias/<int:categoria_id>/eliminar/", eliminar_categoria, name="eliminar_categoria"),
    path("apoderados/<int:apoderado_id>/", apoderado_detalle, name="apoderado_detalle"),
    path("apoderados/<int:apoderado_id>/editar/", editar_apoderado, name="editar_apoderado"),
    path("pagos/<int:mensualidad_id>/registrar/", registrar_pago, name="registrar_pago"),
    path("pagos/jugador/<int:jugador_id>/", historial_pagos_jugador, name="historial_pagos_jugador"),
    path("pagos/deudores/", deudores, name="deudores"),
]