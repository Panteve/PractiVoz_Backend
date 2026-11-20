from django.db import IntegrityError

from common.exceptions import ReglaNegocioError

from ..models import Empresa


class EmpresaRepository:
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
        consulta = Empresa.objects.all()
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
