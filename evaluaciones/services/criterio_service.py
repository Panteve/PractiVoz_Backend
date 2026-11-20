from common.exceptions import NoEncontradoError, ReglaNegocioError
from usuarios.models import Rol

from ..repositories import CriterioRepository

SUMA_PESOS_REQUERIDA = 100


class CriterioService:
    def __init__(self, repo=None):
        self.repo = repo or CriterioRepository()

    def listar(self, usuario):
        # El estudiante solo necesita los activos, que son los que puntúa
        return self.repo.listar(solo_activos=usuario.rol != Rol.ADMIN)

    def suma_pesos_activos(self):
        return self.repo.suma_pesos_activos()

    def pesos_completos(self):
        return self.suma_pesos_activos() == SUMA_PESOS_REQUERIDA

    # --- Admin ---
    # Se puede guardar con una suma distinta de 100 mientras se ajustan varios criterios;
    # mientras tanto no se aceptan evaluaciones nuevas ni cambios de puntajes.

    def crear(self, nombre, peso, descripcion="", activo=True):
        self._exigir_nombre_libre(nombre)
        return self.repo.crear(nombre=nombre, peso=peso, descripcion=descripcion, activo=activo)

    def editar(self, criterio_id, **datos):
        criterio = self.repo.obtener_por_id(criterio_id)
        if criterio is None:
            raise NoEncontradoError("El criterio no existe")
        if "nombre" in datos:
            self._exigir_nombre_libre(datos["nombre"], excluir_id=criterio.id)
        for campo, valor in datos.items():
            setattr(criterio, campo, valor)
        return self.repo.guardar(criterio)

    def _exigir_nombre_libre(self, nombre, excluir_id=None):
        if self.repo.existe_nombre(nombre, excluir_id=excluir_id):
            raise ReglaNegocioError("Ya existe un criterio con ese nombre")
