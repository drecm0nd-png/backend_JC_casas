from rest_framework.exceptions import Throttled
from rest_framework.views import exception_handler


def formato_error(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    detail = response.data
    if isinstance(exc, Throttled):
        code = "demasiadas_solicitudes"
        message = "Has realizado demasiados intentos. Espera antes de volver a intentarlo."
        details = {"reintentar_en_segundos": exc.wait} if exc.wait else {}
    elif isinstance(detail, dict) and "detail" in detail:
        code = getattr(detail["detail"], "code", "error")
        message = str(detail["detail"])
        details = {}
    else:
        code = "validacion"
        message = "Los datos enviados no son válidos."
        details = detail
    response.data = {"error": {"code": str(code), "message": message, "details": details}}
    return response
