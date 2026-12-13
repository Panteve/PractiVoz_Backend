"""Pruebas unitarias de PracticaService (U1).

Aíslan la regla de negocio de la base de datos: los repositorios se reemplazan por Mock
y la fecha de "hoy" se inyecta, así que nada depende del calendario real.
"""
from datetime import date
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from common.exceptions import ReglaNegocioError
from practicas.services import MAX_PRACTICAS_ACTIVAS
from practicas.tests.helpers import (crear_servicio, empresa_repo_con_empresa_visible, repo_con_cupo,)



# transaction.atomic() abriría una conexión real; en una prueba unitaria se reemplaza.
@patch("practicas.services.practica_service.transaction")
class DeclararPracticaTests(SimpleTestCase):
    datos = dict(fecha_inicio=date(2026, 3, 1), fecha_fin=date(2026, 8, 31), empresa_id=7) # Datos de prueba para declarar una práctica

    def setUp(self):
        self.estudiante = Mock(id=1)

    # --- U1 ---
    def test_u1_rechaza_la_cuarta_practica_activa(self, _transaction): # Control negativo: con 3 activas ya no queda cupo
        repo = repo_con_cupo(activas=MAX_PRACTICAS_ACTIVAS)
        servicio = crear_servicio(repo, empresa_repo_con_empresa_visible())

        with self.assertRaises(ReglaNegocioError) as ctx:
            servicio.declarar(self.estudiante, **self.datos)

        self.assertIn("3 prácticas activas", ctx.exception.mensaje)
        repo.crear.assert_not_called()

    def test_u1_acepta_la_tercera_practica(self, _transaction): 
        # Control positivo: con 2 activas todavía queda un cupo
        repo = repo_con_cupo(activas=MAX_PRACTICAS_ACTIVAS - 1)
        servicio = crear_servicio(repo, empresa_repo_con_empresa_visible()) # asegura que la empresa existe y es visible

        servicio.declarar(self.estudiante, **self.datos)

        repo.crear.assert_called_once()