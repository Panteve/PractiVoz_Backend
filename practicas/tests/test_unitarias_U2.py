"""Pruebas unitarias de PracticaService (U2).

Aíslan la regla de negocio de la base de datos: los repositorios se reemplazan por Mock
y la fecha de "hoy" se inyecta, así que nada depende del calendario real.
"""

from datetime import date
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from common.exceptions import ReglaNegocioError
from practicas.tests.helpers import (repo_con_cupo, empresa_repo_con_empresa_visible, crear_servicio)
    
@patch("practicas.services.practica_service.transaction")
class SolapamientoTests(SimpleTestCase):
    datos = dict(fecha_inicio=date(2026, 3, 1), fecha_fin=date(2026, 8, 31), empresa_id=7)

    def setUp(self):
        self.estudiante = Mock(id=1)

# --- U2 ---
    def test_u2_rechaza_fechas_que_se_solapan_con_otra_activa(self, _transaction): # Control negativo: si las fechas se cruzan con otra práctica activa, no se puede declarar
        repo = repo_con_cupo(activas=1, solapa=True)
        servicio = crear_servicio(repo, empresa_repo_con_empresa_visible())

        with self.assertRaises(ReglaNegocioError) as ctx: # Control negativo: si las fechas se cruzan con otra práctica activa, no se puede declarar
            servicio.declarar(self.estudiante, **self.datos)

        self.assertIn("se cruzan", ctx.exception.mensaje)
        repo.existe_solapamiento.assert_called_once_with(
            self.estudiante.id, self.datos["fecha_inicio"], self.datos["fecha_fin"]
        )
        repo.crear.assert_not_called()

    def test_u2_acepta_fechas_sin_solapamiento(self, _transaction): # Control positivo: si las fechas no se cruzan con otra práctica activa, se puede declarar
        repo = repo_con_cupo(activas=1, solapa=False)
        servicio = crear_servicio(repo, empresa_repo_con_empresa_visible()) # asegura que la empresa existe y es visible

        servicio.declarar(self.estudiante, **self.datos)#llamada al método declarar con las fechas de prueba

        repo.crear.assert_called_once()