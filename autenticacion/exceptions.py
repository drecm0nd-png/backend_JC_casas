from rest_framework.views import exception_handler


def formato_error(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        code = getattr(detail["detail"], "code", "error")
        message = str(detail["detail"])
        details = {}
    else:
        code = "validacion"
        message = "Los datos enviados no son válidos."
        details = detail
    response.data = {"error": {"code": str(code), "message": message, "details": details}}
    return response
