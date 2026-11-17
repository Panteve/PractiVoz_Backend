from rest_framework.response import Response
from rest_framework.views import exception_handler

from .exceptions import ErrorNegocio


def manejador_errores(exc, context):
    if isinstance(exc, ErrorNegocio):
        return Response({"detail": exc.mensaje}, status=exc.status_code)
    return exception_handler(exc, context)