from django.db import transaction
from django.utils import timezone

from common.exceptions import NoEncontradoError, ReglaNegocioError
from empresas.models import EstadoEmpresa
from empresas.repositories import EmpresaRepository
from empresas.services import EmpresaService
from usuarios.models import Rol

from ..models import EstadoPractica
from ..repositories import PracticaRepository
from .fechas import sumar_meses

MAX_PRACTICAS_ACTIVAS = 3
MESES_MINIMOS_PARA_EVALUAR = 2


class PracticaService:
    def __init__(self, repo=None, empresa_repo=None, empresa_service=None, hoy=None):
        self.repo = repo or PracticaRepository()
        self.empresa_repo = empresa_repo or EmpresaRepository()
        self.empresa_service = empresa_service or EmpresaService()
        self._hoy = hoy

    @property
    def hoy(self):
        return self._hoy or timezone.localdate()

    # --- Consulta ---

    def listar(self, usuario, empresa_id=None, estado=None):
        if usuario.rol == Rol.ADMIN:
            return self.repo.listar(empresa_id=empresa_id, estado=estado)
        # El estudiante solo ve las suyas
        return self.repo.listar(estudiante_id=usuario.id, estado=estado)

    def obtener(self, usuario, practica_id):
        practica = self.repo.obtener_por_id(practica_id)
        # Si no existe o es de otro estudiante, la respuesta es la misma: no revela que existe
        if practica is None or (usuario.rol != Rol.ADMIN and practica.estudiante_id != usuario.id):
            raise NoEncontradoError("La práctica no existe")
        return practica

    def puede_evaluar(self, practica):
        if practica.estado != EstadoPractica.ACTIVA or self.repo.tiene_evaluacion(practica):
            return False
        if practica.empresa.estado == EstadoEmpresa.OCULTA:
            return False
        return self._es_evaluable(practica.fecha_inicio, practica.fecha_fin)

    def cupos(self, estudiante):
        return {"usadas": self.repo.contar_activas(estudiante.id), "maximo": MAX_PRACTICAS_ACTIVAS}

    # --- Estudiante ---
    def declarar(self, estudiante, fecha_inicio, fecha_fin, cargo="", empresa_id=None, empresa_nueva=None):
        self._validar_fechas(fecha_inicio, fecha_fin)

        # Todo o nada: si la práctica no se puede crear, la empresa nueva tampoco queda
        with transaction.atomic():
            self.repo.bloquear_estudiante(estudiante.id)

            if self.repo.contar_activas(estudiante.id) >= MAX_PRACTICAS_ACTIVAS:
                raise ReglaNegocioError(
                    f"Ya tienes {MAX_PRACTICAS_ACTIVAS} prácticas activas; anula una para declarar otra"
                )
            if self.repo.existe_solapamiento(estudiante.id, fecha_inicio, fecha_fin):
                raise ReglaNegocioError("Las fechas se cruzan con otra de tus prácticas activas")

            if empresa_nueva is not None:
                empresa = self.empresa_service.crear(estudiante, **empresa_nueva)
            else:
                empresa = self._empresa_disponible(empresa_id)

            return self.repo.crear(
                estudiante=estudiante,
                empresa=empresa,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                cargo=cargo,
            )

    def editar(self, estudiante, practica_id, **datos):
        practica = self._propia(estudiante, practica_id)
        self._exigir_activa(practica)

        cambia_fechas = any(
            campo in datos and datos[campo] != getattr(practica, campo)
            for campo in ("fecha_inicio", "fecha_fin")
        )
        if cambia_fechas and self.repo.tiene_evaluacion(practica):
            raise ReglaNegocioError("La práctica ya tiene una evaluación: solo puedes cambiar el cargo")

        inicio = datos.get("fecha_inicio", practica.fecha_inicio)
        fin = datos.get("fecha_fin", practica.fecha_fin)
        if cambia_fechas:
            self._validar_fechas(inicio, fin)
            if self.repo.existe_solapamiento(estudiante.id, inicio, fin, excluir_id=practica.id):
                raise ReglaNegocioError("Las fechas se cruzan con otra de tus prácticas activas")

        practica.fecha_inicio = inicio
        practica.fecha_fin = fin
        if "cargo" in datos:
            practica.cargo = datos["cargo"]
        return self.repo.guardar(practica)

    # --- Estudiante (la suya) o admin ---

    def anular(self, usuario, practica_id):
        practica = self.obtener(usuario, practica_id)
        self._exigir_activa(practica)
        practica.estado = EstadoPractica.ANULADA
        practica.fecha_anulacion = timezone.now()
        # Cuando exista Evaluaciones: aquí su evaluación deja de contar y se recalcula el promedio
        return self.repo.guardar(practica)

    # --- Apoyo ---

    def _validar_fechas(self, inicio, fin):
        if fin < inicio:
            raise ReglaNegocioError("La fecha de fin no puede ser anterior a la de inicio")
        if inicio > self.hoy:
            raise ReglaNegocioError("No puedes declarar una práctica que todavía no ha empezado")
        # Se declara para evaluar de una vez: la práctica ya debe permitir evaluarla
        if not self._es_evaluable(inicio, fin):
            raise ReglaNegocioError(
                f"Solo puedes declarar una práctica que ya terminó o en la que llevas al menos "
                f"{MESES_MINIMOS_PARA_EVALUAR} meses, para que puedas evaluarla de una vez"
            )

    def _es_evaluable(self, inicio, fin):
        """La práctica ya terminó, o el estudiante lleva al menos los meses mínimos en ella."""
        ya_termino = fin <= self.hoy
        cumplio_meses = sumar_meses(inicio, MESES_MINIMOS_PARA_EVALUAR) <= self.hoy
        return ya_termino or cumplio_meses

    def _empresa_disponible(self, empresa_id):
        empresa = self.empresa_repo.obtener_por_id(empresa_id)
        if empresa is None:
            raise NoEncontradoError("La empresa no existe")
        if empresa.estado == EstadoEmpresa.OCULTA:
            raise ReglaNegocioError("Esa empresa no está disponible")
        return empresa

    def _propia(self, estudiante, practica_id):
        practica = self.repo.obtener_por_id(practica_id)
        if practica is None or practica.estudiante_id != estudiante.id:
            raise NoEncontradoError("La práctica no existe")
        return practica

    def _exigir_activa(self, practica):
        if practica.estado != EstadoPractica.ACTIVA:
            raise ReglaNegocioError("La práctica está anulada")
