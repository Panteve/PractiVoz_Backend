from django.db.models import Sum

from ..models import Criterio


class CriterioRepository:
    def listar(self, solo_activos=False):
        consulta = Criterio.objects.all()
        if solo_activos:
            consulta = consulta.filter(activo=True)
        return consulta

    def obtener_por_id(self, criterio_id):
        return Criterio.objects.filter(pk=criterio_id).first()

    def existe_nombre(self, nombre, excluir_id=None):
        consulta = Criterio.objects.filter(nombre__iexact=nombre)
        if excluir_id is not None:
            consulta = consulta.exclude(pk=excluir_id)
        return consulta.exists()

    def suma_pesos_activos(self):
        return Criterio.objects.filter(activo=True).aggregate(total=Sum("peso"))["total"] or 0

    def crear(self, **datos):
        return Criterio.objects.create(**datos)

    def guardar(self, criterio):
        criterio.save()
        return criterio
