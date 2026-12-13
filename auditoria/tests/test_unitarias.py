"""Pruebas de la consulta de autor y su registro en auditoría (U12)."""
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from auditoria.repositories import ConsultaAutorRepository
from auditoria.services import AuditoriaService
from common.exceptions import NoEncontradoError


# Se simula la transacción para que la prueba no abra una conexión a la base de datos.
@patch("auditoria.services.auditoria_service.transaction")
class ConsultaAutorTests(SimpleTestCase):
    def setUp(self):
        self.admin = Mock(id=1)
        self.motivo = "Comentario ofensivo contra un compañero de práctica"
        self.evaluacion = Mock(id=5, practica=Mock(estudiante=Mock(id=2)))
        self.repo = Mock(spec=ConsultaAutorRepository)
        self.repo.obtener_evaluacion_con_autor.side_effect = {5: self.evaluacion}.get
        self.servicio = AuditoriaService(repo=self.repo)

    def test_u12_registra_la_consulta_y_devuelve_el_autor(self, _transaction):
        """CP-055 · U12 · Se registran el administrador, la evaluación y el motivo."""
        consulta, autor = self.servicio.consultar_autor(self.admin, 5, self.motivo)

        self.repo.registrar.assert_called_once_with(self.admin, self.evaluacion, self.motivo)
        self.assertIs(consulta, self.repo.registrar.return_value)
        self.assertIs(autor, self.evaluacion.practica.estudiante)

    def test_u12_no_registra_una_evaluacion_inexistente(self, _transaction):
        """CP-055 · U12 · Una evaluación inexistente produce un error 404 sin registro."""
        with self.assertRaisesRegex(NoEncontradoError, "La evaluación no existe") as error:
            self.servicio.consultar_autor(self.admin, 999, self.motivo)

        self.assertEqual(error.exception.status_code, 404)
        self.repo.registrar.assert_not_called()

    def test_u12_no_entrega_el_autor_si_falla_el_registro(self, _transaction):
        """CP-055 · U12 · Si falla la auditoría, la consulta no revela el autor."""
        self.repo.registrar.side_effect = RuntimeError("No se pudo registrar la consulta")

        with self.assertRaisesRegex(RuntimeError, "No se pudo registrar la consulta"):
            self.servicio.consultar_autor(self.admin, 5, self.motivo)
