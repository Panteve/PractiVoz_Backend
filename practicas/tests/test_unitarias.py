"""Pruebas unitarias de PracticaService (U1, U2 y U3).

Aíslan la regla de negocio de la base de datos: los repositorios se reemplazan por Mock
y la fecha de "hoy" se inyecta, así que nada depende del calendario real.
"""
from datetime import date
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from common.exceptions import ReglaNegocioError
from empresas.models import EstadoEmpresa
from practicas.models import EstadoPractica
from practicas.services import MAX_PRACTICAS_ACTIVAS, PracticaService

HOY = date(2026, 6, 15)


def crear_servicio(repo=None, empresa_repo=None): # Crea un PracticaService con repositorios simulados (Mock) y fecha fija
    return PracticaService(
        repo=repo or Mock(),
        empresa_repo=empresa_repo or Mock(),
        empresa_service=Mock(),
        hoy=HOY,
    )


def repo_con_cupo(activas=0, solapa=False): # Crea un PracticaRepository simulado (Mock) con el número de prácticas activas y si hay solapamiento
    repo = Mock()
    repo.contar_activas.return_value = activas
    repo.existe_solapamiento.return_value = solapa
    return repo


def empresa_repo_con_empresa_visible(): # Crea un EmpresaRepository simulado (Mock) que devuelve una empresa visible
    empresa_repo = Mock()
    empresa_repo.obtener_por_id.return_value = Mock(estado=EstadoEmpresa.VISIBLE)
    return empresa_repo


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


# --- U3: regla de 2 meses para evaluar (hoy = 2026-06-15; 2 meses desde el 15/04 = 15/06) ---
class ReglaDosMesesTests(SimpleTestCase): #clase de prueba para la regla de negocio de 2 meses para evaluar una práctica
    def practica(self, inicio, fin):# Crea un objeto Practica simulado (Mock) con las fechas de inicio y fin dadas
        return Mock(
            estado=EstadoPractica.ACTIVA,
            empresa=Mock(estado=EstadoEmpresa.VISIBLE),
            fecha_inicio=inicio,
            fecha_fin=fin,
        )

    def servicio(self): # Crea un PracticaService con un PracticaRepository simulado (Mock) que no tiene evaluaciones
        repo = Mock()
        repo.tiene_evaluacion.return_value = False
        return crear_servicio(repo)

    def test_u3_un_dia_antes_de_cumplir_2_meses_no_puede_evaluar(self): #metodo de prueba para verificar que una práctica que aún no cumple 2 meses no puede ser evaluada
        practica = self.practica(date(2026, 4, 16), date(2026, 12, 31)) # se le asigna una fecha de inicio y fin a la práctica simulada
        self.assertFalse(self.servicio().puede_evaluar(practica)) #assert flase sirve para verificar que la práctica no puede ser evaluada

    def test_u3_el_mismo_dia_que_cumple_2_meses_puede_evaluar(self):
        practica = self.practica(date(2026, 4, 15), date(2026, 12, 31))
        self.assertTrue(self.servicio().puede_evaluar(practica))

    def test_u3_practica_ya_terminada_puede_evaluar_aunque_durara_menos_de_2_meses(self):
        practica = self.practica(date(2026, 6, 1), date(2026, 6, 10))
        self.assertTrue(self.servicio().puede_evaluar(practica))

    def test_u3_practica_que_termina_hoy_puede_evaluar(self):
        practica = self.practica(date(2026, 6, 1), HOY)
        self.assertTrue(self.servicio().puede_evaluar(practica))