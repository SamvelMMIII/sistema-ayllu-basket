from transbank.common.integration_api_keys import IntegrationApiKeys
from transbank.common.integration_commerce_codes import IntegrationCommerceCodes
from transbank.common.integration_type import IntegrationType
from transbank.common.options import WebpayOptions
from transbank.webpay.webpay_plus.transaction import Transaction


def obtener_cliente_webpay():
    opciones = WebpayOptions(
        IntegrationCommerceCodes.WEBPAY_PLUS,
        IntegrationApiKeys.WEBPAY,
        IntegrationType.TEST,
    )
    return Transaction(opciones)


def crear_transaccion_webpay(orden_compra, sesion_id, monto, url_retorno):
    if monto <= 0:
        raise ValueError("El monto debe ser mayor que cero.")

    return obtener_cliente_webpay().create(
        orden_compra,
        sesion_id,
        monto,
        url_retorno,
    )


def confirmar_transaccion_webpay(token):
    return obtener_cliente_webpay().commit(token)


def devolver_transaccion_webpay(token, monto):
    if monto <= 0:
        raise ValueError("El monto debe ser mayor que cero.")

    return obtener_cliente_webpay().refund(token, monto)