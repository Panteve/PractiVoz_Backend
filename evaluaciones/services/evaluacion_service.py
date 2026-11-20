from decimal import ROUND_HALF_UP, Decimal

from django.db import IntegrityError, transaction

from common.exceptions import NoEncontradoError, ReglaNegocioError
from empresas.models import EstadoEmpresa
from practicas.models import EstadoPractica
from practicas.services import MESES_MINIMOS_PARA_EVALUAR, PracticaService
from usuarios.models import Rol

from ..models import EstadoComentario, EstadoEvaluacion
from ..repositories import CriterioRepository, EvaluacionRepository
from .criterio_service import CriterioService

# Provisional: el límite definitivo sigue pendiente en el contexto del proyecto
MAX_CARACTERES_COMENTARIO = 1000


class EvaluacionService:
    def __init__(self, repo=None, criterio_repo=None, criterio_service=None, practica_service=None):
        self.repo = repo or EvaluacionRepository()
        self.criterio_repo = criterio_repo or CriterioRepository()
        self.criterio_service = criterio_service or CriterioService(self.criterio_repo)
        self.practica_service = practica_service or PracticaService()

    # --- Consulta ---

    def listar(self, usuario, empresa_id=None, estado=None):
        if usuario.rol == Rol.ADMIN:
            return self.repo.listar(empresa_id=empresa_id, estado=estado)
        # El estudiante solo ve las suyas
        return self.repo.listar(estudiante_id=usuario.id, estado=estado)

    def obtener(self, usuario, evaluacion_id):
        evaluacion = self.repo.obtener_por_id(evaluacion_id)
        # Si no existe o es de otro estudiante, la respuesta es la misma: no revela que existe
        if evaluacion is None or (
            usuario.rol != Rol.ADMIN and evaluacion.practica.estudiante_id != usuario.id
        ):
            raise NoEncontradoError("La evaluación no existe")
        return evaluacion

    # --- Estudiante ---

    def declarar_y_evaluar(self, estudiante, puntajes, comentario="", **datos_practica):
        """Declara la práctica y la evalúa en el mismo paso. Si la evaluación no procede
        (por ejemplo, todavía no cumple el tiempo), no se guarda ni la práctica."""
        with transaction.atomic():
            practica = self.practica_service.declarar(estudiante, **datos_practica)
            self.crear(estudiante, practica.id, puntajes, comentario)
        return practica

    def crear(self, estudiante, practica_id, puntajes, comentario=""):
        practica = self.practica_service.obtener(estudiante, practica_id)
        self._exigir_evaluable(practica)

        pares = self._validar_puntajes(puntajes)
        comentario = self._limpiar_comentario(comentario)
        try:
            with transaction.atomic():
                return self.repo.crear(
                    practica=practica,
                    puntaje_total=self._calcular_total(pares),
                    puntajes=pares,
                    comentario=comentario,
                    estado_comentario=EstadoComentario.PENDIENTE if comentario else "",
                )
        except IntegrityError:
            # Dos envíos a la vez: la restricción de una evaluación por práctica frena el segundo
            raise ReglaNegocioError("Esta práctica ya tiene una evaluación; puedes editarla")

    def editar(self, estudiante, evaluacion_id, puntajes=None, comentario=None):
        evaluacion = self._propia(estudiante, evaluacion_id)
        if evaluacion.estado == EstadoEvaluacion.OCULTA:
            raise ReglaNegocioError("La evaluación fue ocultada por moderación y no se puede editar")
        if evaluacion.practica.estado != EstadoPractica.ACTIVA:
            raise ReglaNegocioError("La práctica está anulada: su evaluación ya no se puede editar")

        with transaction.atomic():
            if puntajes is not None:
                pares = self._validar_puntajes(puntajes)
                self.repo.reemplazar_puntajes(evaluacion, pares)
                evaluacion.puntaje_total = self._calcular_total(pares)
            if comentario is not None:
                self._cambiar_comentario(evaluacion, self._limpiar_comentario(comentario))
            return self.repo.guardar(evaluacion)

    def retirar(self, estudiante, evaluacion_id):
        evaluacion = self._propia(estudiante, evaluacion_id)
        if evaluacion.estado != EstadoEvaluacion.ACTIVA:
            raise ReglaNegocioError("Solo puedes retirar una evaluación publicada")
        evaluacion.estado = EstadoEvaluacion.RETIRADA
        return self.repo.guardar(evaluacion)

    def publicar(self, estudiante, evaluacion_id):
        # Es la misma evaluación: se vuelve a publicar, no se crea otra
        evaluacion = self._propia(estudiante, evaluacion_id)
        if evaluacion.estado != EstadoEvaluacion.RETIRADA:
            raise ReglaNegocioError("Solo puedes volver a publicar una evaluación retirada")
        if evaluacion.practica.estado != EstadoPractica.ACTIVA:
            raise ReglaNegocioError("No puedes volver a publicar la evaluación de una práctica anulada")
        evaluacion.estado = EstadoEvaluacion.ACTIVA
        return self.repo.guardar(evaluacion)

    def retirar_comentario(self, estudiante, evaluacion_id):
        evaluacion = self._propia(estudiante, evaluacion_id)
        estado = evaluacion.estado_comentario
        if estado == EstadoComentario.APROBADO:
            raise ReglaNegocioError(
                "Un comentario aprobado no se puede retirar; puedes editarlo y volverá a revisión"
            )
        if estado not in (EstadoComentario.PENDIENTE, EstadoComentario.RECHAZADO):
            raise ReglaNegocioError("No hay un comentario que se pueda retirar")
        evaluacion.estado_comentario = EstadoComentario.RETIRADO
        return self.repo.guardar(evaluacion)

    # --- Admin ---

    def ocultar(self, evaluacion_id):
        evaluacion = self._obtener(evaluacion_id)
        if evaluacion.estado == EstadoEvaluacion.OCULTA:
            raise ReglaNegocioError("La evaluación ya está oculta")
        evaluacion.estado = EstadoEvaluacion.OCULTA
        return self.repo.guardar(evaluacion)

    def listar_comentarios(self, estado_comentario=EstadoComentario.PENDIENTE):
        # Los más antiguos primero: es una cola de moderación
        return self.repo.listar(estado_comentario=estado_comentario).order_by("fecha_actualizacion")

    def aprobar_comentario(self, evaluacion_id):
        evaluacion = self._obtener(evaluacion_id)
        self._exigir_comentario(evaluacion, EstadoComentario.PENDIENTE, "Solo se aprueba un comentario pendiente")
        evaluacion.estado_comentario = EstadoComentario.APROBADO
        evaluacion.motivo_rechazo = ""
        return self.repo.guardar(evaluacion)

    def rechazar_comentario(self, evaluacion_id, motivo):
        evaluacion = self._obtener(evaluacion_id)
        self._exigir_comentario(evaluacion, EstadoComentario.PENDIENTE, "Solo se rechaza un comentario pendiente")
        evaluacion.estado_comentario = EstadoComentario.RECHAZADO
        evaluacion.motivo_rechazo = motivo
        return self.repo.guardar(evaluacion)

    def ocultar_comentario(self, evaluacion_id):
        evaluacion = self._obtener(evaluacion_id)
        self._exigir_comentario(evaluacion, EstadoComentario.APROBADO, "Solo se oculta un comentario aprobado")
        evaluacion.estado_comentario = EstadoComentario.OCULTO
        return self.repo.guardar(evaluacion)

    # --- Apoyo ---

    def _exigir_evaluable(self, practica):
        # Mismas condiciones que PracticaService.puede_evaluar, cada una con su mensaje
        if self.practica_service.repo.tiene_evaluacion(practica):
            raise ReglaNegocioError("Esta práctica ya tiene una evaluación; puedes editarla")
        if practica.estado != EstadoPractica.ACTIVA:
            raise ReglaNegocioError("La práctica está anulada")
        if practica.empresa.estado == EstadoEmpresa.OCULTA:
            raise ReglaNegocioError("Esa empresa no está disponible para evaluar")
        if not self.practica_service.cumple_tiempo(practica):
            raise ReglaNegocioError(
                f"Todavía no puedes evaluar esta práctica: debe haber terminado o llevar al menos "
                f"{MESES_MINIMOS_PARA_EVALUAR} meses. Podrás evaluarla cuando cumpla el tiempo"
            )

    def _validar_puntajes(self, puntajes):
        """Recibe {criterio_id: puntaje} y devuelve [(criterio, puntaje)] con todos los activos."""
        if not self.criterio_service.pesos_completos():
            raise ReglaNegocioError(
                "Los criterios de evaluación se están ajustando; inténtalo de nuevo más tarde"
            )
        activos = {criterio.id: criterio for criterio in self.criterio_repo.listar(solo_activos=True)}

        if set(puntajes) - set(activos):
            raise ReglaNegocioError("Hay puntajes para criterios que no existen o no están activos")
        faltantes = [criterio.nombre for criterio_id, criterio in activos.items() if criterio_id not in puntajes]
        if faltantes:
            raise ReglaNegocioError(f"Falta puntuar: {', '.join(faltantes)}")

        return [(criterio, puntajes[criterio_id]) for criterio_id, criterio in activos.items()]

    def _calcular_total(self, pares):
        # Promedio ponderado: suma(puntaje × peso) / suma(pesos), con 2 decimales
        suma_pesos = sum(criterio.peso for criterio, _ in pares)
        suma = sum(Decimal(puntaje) * criterio.peso for criterio, puntaje in pares)
        return (suma / suma_pesos).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _limpiar_comentario(self, comentario):
        comentario = (comentario or "").strip()
        if len(comentario) > MAX_CARACTERES_COMENTARIO:
            raise ReglaNegocioError(f"El comentario no puede pasar de {MAX_CARACTERES_COMENTARIO} caracteres")
        return comentario

    def _cambiar_comentario(self, evaluacion, comentario):
        estado = evaluacion.estado_comentario
        sin_comentario = estado in ("", EstadoComentario.RETIRADO)
        if estado == EstadoComentario.OCULTO:
            raise ReglaNegocioError("El comentario fue ocultado por moderación y no se puede editar")
        if not comentario:
            if sin_comentario:
                return
            raise ReglaNegocioError("Para quitar el comentario, retíralo")
        if comentario == evaluacion.comentario and not sin_comentario:
            return
        # Texto nuevo o editado: vuelve a revisión
        evaluacion.comentario = comentario
        evaluacion.estado_comentario = EstadoComentario.PENDIENTE
        evaluacion.motivo_rechazo = ""

    def _obtener(self, evaluacion_id):
        evaluacion = self.repo.obtener_por_id(evaluacion_id)
        if evaluacion is None:
            raise NoEncontradoError("La evaluación no existe")
        return evaluacion

    def _propia(self, estudiante, evaluacion_id):
        evaluacion = self.repo.obtener_por_id(evaluacion_id)
        if evaluacion is None or evaluacion.practica.estudiante_id != estudiante.id:
            raise NoEncontradoError("La evaluación no existe")
        return evaluacion

    def _exigir_comentario(self, evaluacion, estado, mensaje):
        if evaluacion.estado_comentario != estado:
            raise ReglaNegocioError(mensaje)
