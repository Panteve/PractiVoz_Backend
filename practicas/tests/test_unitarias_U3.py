
"""Pruebas unitarias de PracticaService (U3).

Aíslan la regla de negocio de la base de datos: los repositorios se reemplazan por Mock
y la fecha de "hoy" se inyecta, así que nada depende del calendario real.
"""
# --- U3: regla de 2 meses para evaluar (hoy = 2026-06-15; 2 meses desde el 15/04 = 15/06) ---
from datetime import date
from unittest.mock import Mock

from django.test.testcases import SimpleTestCase


from empresas.models import EstadoEmpresa
from practicas.models import EstadoPractica
from practicas.tests.helpers import HOY, crear_servicio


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