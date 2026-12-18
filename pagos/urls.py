from django.urls import path

from .views.administracion import (
    deudores,
    devolver_pago_webpay,
    editar_mensualidad,
    enviar_recordatorio_pago,
    historial_pagos_jugador,
    pagos,
    registrar_pago,
    resumen_financiero,
)
from .views.mi_cuenta import (
    comprobante_pago,
    iniciar_pago_webpay,
    mis_pagos,
    retorno_webpay,
)

app_name = "pagos"

urlpatterns = [
    path("pagos/", pagos, name="pagos"),
    path("pagos/resumen/", resumen_financiero, name="resumen_financiero"),
    path(
        "pagos/<int:mensualidad_id>/editar/",
        editar_mensualidad,
        name="editar_mensualidad",
    ),
    path(
        "pagos/<int:mensualidad_id>/registrar/",
        registrar_pago,
        name="registrar_pago",
    ),
    path(
        "pagos/jugador/<int:jugador_id>/",
        historial_pagos_jugador,
        name="historial_pagos_jugador",
    ),
    path("pagos/deudores/", deudores, name="deudores"),
    path(
        "pagos/<int:mensualidad_id>/recordatorio/",
        enviar_recordatorio_pago,
        name="enviar_recordatorio_pago",
    ),
    path(
        "pagos/<int:mensualidad_id>/devolver-webpay/",
        devolver_pago_webpay,
        name="devolver_pago_webpay",
    ),
    path("pagos/webpay/retorno/", retorno_webpay, name="retorno_webpay"),
    path("mi-cuenta/pagos/", mis_pagos, name="mis_pagos"),
    path(
        "mi-cuenta/pagos/<int:mensualidad_id>/comprobante/",
        comprobante_pago,
        name="comprobante_pago",
    ),
    path(
        "mi-cuenta/pagos/<int:mensualidad_id>/webpay/",
        iniciar_pago_webpay,
        name="iniciar_pago_webpay",
    ),
]