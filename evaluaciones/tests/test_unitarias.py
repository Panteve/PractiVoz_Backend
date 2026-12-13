"""Pruebas de puntajes, publicación y moderación de comentarios (U4 a U8)."""
from decimal import Decimal
from unittest.mock import Mock

from django.test import SimpleTestCase

from common.exceptions import ReglaNegocioError
from evaluaciones.models import EstadoComentario, EstadoEvaluacion
from evaluaciones.repositories import CriterioRepository, EvaluacionRepository
from evaluaciones.services import EvaluacionService
from practicas.models import EstadoPractica


class PuntajesTests(SimpleTestCase):
    def setUp(self):
        self.criterios = [
            Mock(id=1, nombre="Carga horaria", peso=20),
            Mock(id=2, nombre="Aprendizaje", peso=30),
            Mock(id=3, nombre="Acompañamiento del tutor", peso=25),
            Mock(id=4, nombre="Trato", peso=15),
            Mock(id=5, nombre="Condiciones del puesto", peso=10),
        ]
        self.puntajes = {1: 5, 2: 4, 3: 3, 4: 4, 5: 3}
        self.criterio_repo = Mock(spec=CriterioRepository)
        self.criterio_repo.listar.return_value = self.criterios
        self.criterio_repo.suma_pesos_activos.return_value = 100
        self.servicio = EvaluacionService(repo=Mock(), criterio_repo=self.criterio_repo)

    def test_u4_calcula_el_total_ponderado(self):
        """CP-027 · U4 · Cada puntaje aporta según el peso de su criterio."""
        pares = [(criterio, self.puntajes[criterio.id]) for criterio in self.criterios]

        total = self.servicio._calcular_total(pares)

        self.assertIsInstance(total, Decimal)
        self.assertEqual(total, Decimal("3.85"))
        self.assertEqual(total.as_tuple().exponent, -2)

    def test_u5_falta_puntuar_trato(self):
        """CP-028 · U5 · Se identifica el criterio que falta."""
        del self.puntajes[4]
        with self.assertRaisesRegex(ReglaNegocioError, "Falta puntuar: Trato"):
            self.servicio._validar_puntajes(self.puntajes)

    def test_u5_criterio_inactivo(self):
        """CP-028 · U5 · El criterio 99 no está entre los activos."""
        self.puntajes[99] = 4
        with self.assertRaisesRegex(ReglaNegocioError, "criterios que no existen o no están activos"):
            self.servicio._validar_puntajes(self.puntajes)
        self.criterio_repo.listar.assert_called_once_with(solo_activos=True)

    def test_u5_pesos_invalidos(self):
        """CP-028 · U5 · Los pesos suman 110 % aunque todos los puntajes estén completos."""
        self.criterio_repo.suma_pesos_activos.return_value = 110
        with self.assertRaisesRegex(ReglaNegocioError, "Los criterios de evaluación se están ajustando"):
            self.servicio._validar_puntajes(self.puntajes)


class EvaluacionTests(SimpleTestCase):
    def setUp(self):
        self.repo = Mock(spec=EvaluacionRepository)
        self.servicio = EvaluacionService(repo=self.repo, criterio_repo=Mock())

    def test_u6_no_publica_si_la_practica_esta_anulada(self):
        """CP-029 · U6 · La evaluación sigue retirada y no se guarda."""
        estudiante = Mock(id=1)
        practica = Mock(estudiante_id=estudiante.id, estado=EstadoPractica.ANULADA)
        evaluacion = Mock(id=5, practica=practica, estado=EstadoEvaluacion.RETIRADA)
        self.repo.obtener_por_id.return_value = evaluacion

        mensaje = "No puedes volver a publicar la evaluación de una práctica anulada"
        with self.assertRaisesRegex(ReglaNegocioError, mensaje):
            self.servicio.publicar(estudiante, 5)

        self.assertEqual(evaluacion.estado, EstadoEvaluacion.RETIRADA)
        self.repo.guardar.assert_not_called()

    def test_u7_editar_un_comentario_aprobado_lo_devuelve_a_revision(self):
        """CP-046 · U7 · El texto editado queda pendiente y sin motivo de rechazo."""
        evaluacion = Mock(
            comentario="Buen tutor",
            estado_comentario=EstadoComentario.APROBADO,
            motivo_rechazo="Motivo anterior",
        )
        texto = "Buen tutor y buen ambiente"

        self.servicio._cambiar_comentario(evaluacion, texto)
        self.assertEqual(evaluacion.comentario, texto)
        self.assertEqual(evaluacion.estado_comentario, EstadoComentario.PENDIENTE)
        self.assertEqual(evaluacion.motivo_rechazo, "")

        # Reenviar el mismo texto mantiene el comentario tal como estaba.
        self.servicio._cambiar_comentario(evaluacion, texto)
        self.assertEqual(evaluacion.comentario, texto)
        self.assertEqual(evaluacion.estado_comentario, EstadoComentario.PENDIENTE)
        self.assertEqual(evaluacion.motivo_rechazo, "")

    def test_u8_no_aprueba_un_comentario_rechazado(self):
        """CP-047 · U8 · Solo se puede aprobar un comentario pendiente."""
        evaluacion = Mock(id=7, estado_comentario=EstadoComentario.RECHAZADO)
        self.repo.obtener_por_id.return_value = evaluacion

        with self.assertRaisesRegex(ReglaNegocioError, "Solo se aprueba un comentario pendiente"):
            self.servicio.aprobar_comentario(7)

        self.assertEqual(evaluacion.estado_comentario, EstadoComentario.RECHAZADO)
        self.repo.guardar.assert_not_called()

    def test_u8_rechaza_un_comentario_pendiente_con_motivo(self):
        """CP-047 · U8 · Se guarda el rechazo con su motivo."""
        evaluacion = Mock(id=8, estado_comentario=EstadoComentario.PENDIENTE)
        self.repo.obtener_por_id.return_value = evaluacion
        motivo = "Menciona el nombre del jefe inmediato"

        self.servicio.rechazar_comentario(8, motivo)

        self.assertEqual(evaluacion.estado_comentario, EstadoComentario.RECHAZADO)
        self.assertEqual(evaluacion.motivo_rechazo, motivo)
        self.repo.guardar.assert_called_once_with(evaluacion)
