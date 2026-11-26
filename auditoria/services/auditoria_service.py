from django.db import transaction

from common.exceptions import NoEncontradoError

from ..repositories import ConsultaAutorRepository


class AuditoriaService:
    """Consulta del autor de una evaluación (o de su comentario) y su registro. Solo admin."""

    def __init__(self, repo=None):
        self.repo = repo or ConsultaAutorRepository()

    def consultar_autor(self, admin, evaluacion_id, motivo):
        evaluacion = self.repo.obtener_evaluacion_con_autor(evaluacion_id)
        if evaluacion is None:
            raise NoEncontradoError("La evaluación no existe")
        # Primero queda el registro y solo después se entrega el autor: si el registro
        # no se pudiera guardar, la respuesta tampoco revela nada.
        with transaction.atomic():
            consulta = self.repo.registrar(admin, evaluacion, motivo)
        return consulta, evaluacion.practica.estudiante

    def listar(self, admin_id=None, evaluacion_id=None, desde=None, hasta=None):
        return self.repo.listar(admin_id=admin_id, evaluacion_id=evaluacion_id, desde=desde, hasta=hasta)

    def obtener(self, consulta_id):
        consulta = self.repo.obtener_por_id(consulta_id)
        if consulta is None:
            raise NoEncontradoError("La consulta no existe")
        return consulta
