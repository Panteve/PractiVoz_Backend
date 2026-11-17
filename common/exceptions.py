class ErrorNegocio(Exception):
    status_code = 400

    def __init__(self, mensaje):
        super().__init__(mensaje)
        self.mensaje = mensaje


class ReglaNegocioError(ErrorNegocio):
    status_code = 400


class NoAutorizadoError(ErrorNegocio):
    status_code = 403


class NoEncontradoError(ErrorNegocio):
    status_code = 404