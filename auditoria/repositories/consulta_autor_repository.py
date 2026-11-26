from evaluaciones.models import Evaluacion

from ..models import ConsultaAutor


class ConsultaAutorRepository:
    def obtener_evaluacion_con_autor(self, evaluacion_id):
        return (
            Evaluacion.objects.select_related("practica__estudiante", "practica__empresa")
            .filter(pk=evaluacion_id)
            .first()
        )

    def registrar(self, admin, evaluacion, motivo):
        return ConsultaAutor.objects.create(admin=admin, evaluacion=evaluacion, motivo=motivo)

    def obtener_por_id(self, consulta_id):
        return self._base().filter(pk=consulta_id).first()

    def listar(self, admin_id=None, evaluacion_id=None, desde=None, hasta=None):
        consulta = self._base()
        if admin_id is not None:
            consulta = consulta.filter(admin_id=admin_id)
        if evaluacion_id is not None:
            consulta = consulta.filter(evaluacion_id=evaluacion_id)
        if desde is not None:
            consulta = consulta.filter(fecha__date__gte=desde)
        if hasta is not None:
            consulta = consulta.filter(fecha__date__lte=hasta)
        return consulta

    def _base(self):
        return ConsultaAutor.objects.select_related("admin", "evaluacion__practica__empresa")
