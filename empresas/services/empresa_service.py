from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from common.exceptions import NoEncontradoError, ReglaNegocioError
from evaluaciones.repositories import EvaluacionRepository
from practicas.repositories import PracticaRepository
from usuarios.models import Rol

from ..models import EstadoEmpresa
from ..repositories import EmpresaRepository

# Lo que ve un estudiante en el listado: las ocultas no existen para él
ESTADOS_PARA_ESTUDIANTE = [EstadoEmpresa.VISIBLE, EstadoEmpresa.POR_REVISION]

# Provisional en el contexto del proyecto: con menos evaluaciones no se publica el puntaje
MIN_EVALUACIONES_PARA_PUNTAJE = 3
LIMITE_RANKING_POR_DEFECTO = 20


def redondear(valor):
    return None if valor is None else Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def puntaje_publico(promedio, total_evaluaciones):
    """El puntaje solo se muestra si la empresa alcanza el mínimo de evaluaciones."""
    if total_evaluaciones < MIN_EVALUACIONES_PARA_PUNTAJE:
        return None
    return redondear(promedio)


class EmpresaService:
    def __init__(self, repo=None, practica_repo=None, evaluacion_repo=None):
        self.repo = repo or EmpresaRepository()
        self.practica_repo = practica_repo or PracticaRepository()
        self.evaluacion_repo = evaluacion_repo or EvaluacionRepository()

    # --- Consulta ---

    def listar(self, usuario, texto=None, sector=None, ciudad=None, estado=None):
        if usuario.rol == Rol.ADMIN:
            estados = [estado] if estado else None
        else:
            estados = ESTADOS_PARA_ESTUDIANTE
        return self.repo.listar(estados=estados, texto=texto, sector=sector, ciudad=ciudad)

    def obtener(self, usuario, empresa_id):
        empresa = self.repo.obtener_con_puntaje(empresa_id)
        if empresa is None or (usuario.rol != Rol.ADMIN and empresa.estado == EstadoEmpresa.OCULTA):
            # Para el estudiante una empresa oculta no existe
            raise NoEncontradoError("La empresa no existe")
        return empresa

    def perfil(self, empresa):
        """Puntaje por criterio y comentarios aprobados. `empresa` debe venir de obtener()."""
        publicado = empresa.total_evaluaciones >= MIN_EVALUACIONES_PARA_PUNTAJE
        criterios = self.evaluacion_repo.promedios_por_criterio(empresa.id) if publicado else []
        return {
            "minimo_evaluaciones": MIN_EVALUACIONES_PARA_PUNTAJE,
            "puntajes_por_criterio": [
                {
                    "criterio_id": c["criterio_id"],
                    "nombre": c["criterio__nombre"],
                    "puntaje": float(redondear(c["promedio"])),
                }
                for c in criterios
            ],
            # Anónimos: solo texto, puntaje y fecha; nada de autor, fechas de práctica ni cargo
            "comentarios": [
                {
                    "id": c["id"],
                    "texto": c["comentario"],
                    "puntaje_total": float(c["puntaje_total"]),
                    "fecha": c["fecha_creacion"],
                }
                for c in self.evaluacion_repo.comentarios_aprobados(empresa.id)
            ],
        }

    def ranking(self, sector=None, ciudad=None, limite=LIMITE_RANKING_POR_DEFECTO):
        # Solo empresas visibles que alcanzan el mínimo de evaluaciones
        return self.repo.ranking(MIN_EVALUACIONES_PARA_PUNTAJE, limite, sector=sector, ciudad=ciudad)

    # --- Estudiante (solo desde PracticaService.declarar) ---

    def crear(self, estudiante, **datos):
        if self.repo.existe_nit(datos["nit"]):
            raise ReglaNegocioError("Ya existe una empresa con ese NIT")
        # Toda empresa nueva entra por revisión, sin importar lo que mande el cliente
        return self.repo.crear(
            **datos, estado=EstadoEmpresa.POR_REVISION, creada_por=estudiante
        )

    # --- Admin ---

    def editar(self, empresa_id, **datos):
        empresa = self._obtener(empresa_id)
        if "nit" in datos and self.repo.existe_nit(datos["nit"], excluir_id=empresa.id):
            raise ReglaNegocioError("Ya existe una empresa con ese NIT")
        for campo, valor in datos.items():
            setattr(empresa, campo, valor)
        return self.repo.guardar(empresa)

    def aprobar(self, empresa_id):
        empresa = self._obtener(empresa_id)
        self._exigir_estado(empresa, EstadoEmpresa.POR_REVISION, "Solo se puede aprobar una empresa por revisión")
        empresa.estado = EstadoEmpresa.VISIBLE
        return self.repo.guardar(empresa)

    def rechazar(self, empresa_id, motivo):
        empresa = self._obtener(empresa_id)
        self._exigir_estado(empresa, EstadoEmpresa.POR_REVISION, "Solo se puede rechazar una empresa por revisión")
        empresa.estado = EstadoEmpresa.OCULTA
        empresa.motivo_rechazo = motivo
        return self.repo.guardar(empresa)

    def redirigir(self, empresa_id, destino_id):
        empresa = self._obtener(empresa_id)
        self._exigir_estado(empresa, EstadoEmpresa.POR_REVISION, "Solo se puede redirigir una empresa por revisión")
        if empresa.id == destino_id:
            raise ReglaNegocioError("No se puede redirigir una empresa hacia sí misma")
        destino = self._obtener(destino_id, mensaje="La empresa destino no existe")
        if destino.estado != EstadoEmpresa.VISIBLE:
            raise ReglaNegocioError("Solo se puede redirigir hacia una empresa visible")
        empresa.estado = EstadoEmpresa.OCULTA
        empresa.redirigida_a = destino
        # Todo o nada: la empresa queda redirigida y sus prácticas pasan a la real
        with transaction.atomic():
            self.practica_repo.mover_a_empresa(empresa.id, destino.id)
            return self.repo.guardar(empresa)

    def ocultar(self, empresa_id):
        empresa = self._obtener(empresa_id)
        self._exigir_estado(empresa, EstadoEmpresa.VISIBLE, "Solo se puede ocultar una empresa visible")
        empresa.estado = EstadoEmpresa.OCULTA
        return self.repo.guardar(empresa)

    def mostrar(self, empresa_id):
        empresa = self._obtener(empresa_id)
        self._exigir_estado(empresa, EstadoEmpresa.OCULTA, "La empresa no está oculta")
        if empresa.redirigida_a_id is not None:
            raise ReglaNegocioError("Una empresa redirigida a otra no se puede volver a mostrar")
        empresa.estado = EstadoEmpresa.VISIBLE
        empresa.motivo_rechazo = ""
        return self.repo.guardar(empresa)

    # --- Apoyo ---

    def _obtener(self, empresa_id, mensaje="La empresa no existe"):
        empresa = self.repo.obtener_por_id(empresa_id)
        if empresa is None:
            raise NoEncontradoError(mensaje)
        return empresa

    def _exigir_estado(self, empresa, estado, mensaje):
        if empresa.estado != estado:
            raise ReglaNegocioError(mensaje)
