from django.db import IntegrityError
from django.db.models import Avg, Count, F, Q
from django.db.models.functions import Round

from common.exceptions import ReglaNegocioError
# Solo modelos: los repositorios de empresas no dependen de los services de otras apps
from evaluaciones.models import EstadoEvaluacion
from practicas.models import EstadoPractica

from ..models import Empresa, EstadoEmpresa

# Evaluaciones que cuentan para el puntaje: publicadas y de una práctica que no fue anulada.
# La evaluación cuelga de la práctica (uno a uno), así que el join no duplica filas.
_PUBLICADA = Q(
    practicas__estado=EstadoPractica.ACTIVA,
    practicas__evaluacion__estado=EstadoEvaluacion.ACTIVA,
)


def _con_puntaje(consulta):
    """Agrega puntaje_promedio (sin redondear) y total_evaluaciones a cada empresa."""
    return consulta.annotate(
        puntaje_promedio=Avg("practicas__evaluacion__puntaje_total", filter=_PUBLICADA),
        total_evaluaciones=Count("practicas__evaluacion", filter=_PUBLICADA),
    )


class EmpresaRepository:
    def obtener_con_puntaje(self, empresa_id):
        return _con_puntaje(Empresa.objects.filter(pk=empresa_id)).first()

    def ranking(self, minimo_evaluaciones, limite, sector=None, ciudad=None):
        consulta = _con_puntaje(Empresa.objects.filter(estado=EstadoEmpresa.VISIBLE))
        if sector:
            consulta = consulta.filter(sector=sector)
        if ciudad:
            consulta = consulta.filter(ciudad__unaccent__iexact=ciudad)
        # Desempate: con el mismo puntaje (a 2 decimales), primero la que tiene más evaluaciones
        return (
            consulta.filter(total_evaluaciones__gte=minimo_evaluaciones)
            .annotate(puntaje_redondeado=Round(F("puntaje_promedio"), 2))
            .order_by("-puntaje_redondeado", "-total_evaluaciones", "razon_social")[:limite]
        )

    def obtener_por_id(self, empresa_id):
        return Empresa.objects.filter(pk=empresa_id).first()

    def existe_nit(self, nit, excluir_id=None):
        consulta = Empresa.objects.filter(nit=nit)
        if excluir_id is not None:
            consulta = consulta.exclude(pk=excluir_id)
        return consulta.exists()

    def crear(self, **datos):
        try:
            return Empresa.objects.create(**datos)
        except IntegrityError:
            # Dos registros simultáneos con el mismo NIT pasaron el chequeo del service
            raise ReglaNegocioError("Ya existe una empresa con ese NIT")

    def listar(self, estados=None, texto=None, sector=None, ciudad=None):
        consulta = _con_puntaje(Empresa.objects.all())
        if estados is not None:
            consulta = consulta.filter(estado__in=estados)
        # unaccent: sin importar tildes ni mayúsculas ("logistica" encuentra "Logística",
        # "bogota" encuentra "Bogotá"). Requiere la migración empresas.0002_unaccent.
        if texto:
            consulta = consulta.filter(razon_social__unaccent__icontains=texto)
        if sector:
            consulta = consulta.filter(sector=sector)
        if ciudad:
            consulta = consulta.filter(ciudad__unaccent__iexact=ciudad)
        return consulta

    def guardar(self, empresa):
        try:
            empresa.save()
        except IntegrityError:
            raise ReglaNegocioError("Ya existe una empresa con ese NIT")
        return empresa
