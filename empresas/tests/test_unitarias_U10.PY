"""Pruebas unitarias de EmpresaService (U10).

Los repositorios se reemplazan por Mock: ninguna prueba toca la base de datos.
"""

# --- U10: el puntaje solo se publica con el mínimo de evaluaciones y a 2 decimales ---
from decimal import Decimal
from unittest.mock import Mock

from django.test.testcases import SimpleTestCase

from empresas.services.empresa_service import MIN_EVALUACIONES_PARA_PUNTAJE, EmpresaService, puntaje_publico


class PuntajePublicoTests(SimpleTestCase): #clase de prueba para verificar el puntaje público de una empresa según la cantidad de evaluaciones
    def test_u10_el_minimo_provisional_es_3(self):
        self.assertEqual(MIN_EVALUACIONES_PARA_PUNTAJE, 3) #verifica que el mínimo de evaluaciones para publicar el puntaje sea 3

    def test_u10_no_publica_el_puntaje_con_menos_de_3_evaluaciones(self):
        for total in (0, 1, 2): #itera sobre los totales de evaluaciones menores a 3
            with self.subTest(total=total):
                self.assertIsNone(puntaje_publico(Decimal("4.5"), total))

    def test_u10_publica_el_puntaje_desde_la_tercera_evaluacion(self):
        self.assertEqual(puntaje_publico(Decimal("4.5"), 3), Decimal("4.50")) #verifica que el puntaje público se publica correctamente a partir de la tercera evaluación, redondeado a 2 decimales

    def test_u10_redondea_a_2_decimales(self):
        self.assertEqual(puntaje_publico(Decimal("4.256"), 5), Decimal("4.26")) #verifica que el puntaje se redondee a 2 decimales
        self.assertEqual(puntaje_publico(Decimal("4.254"), 5), Decimal("4.25"))

    def test_u10_el_redondeo_sube_en_la_mitad(self):
        # ROUND_HALF_UP: en la mitad siempre sube. 3.845 -> 3.85 (el redondeo bancario daría 3.84)
        self.assertEqual(puntaje_publico(Decimal("3.855"), 4), Decimal("3.86")) #verifica que el redondeo de puntaje público siga la regla ROUND_HALF_UP, donde los valores en la mitad se redondean hacia arriba
        self.assertEqual(puntaje_publico(Decimal("3.845"), 4), Decimal("3.85"))


class PerfilEmpresaTests(SimpleTestCase):
    def servicio(self, promedios=()):
        evaluacion_repo = Mock() #crea un Mock para el repositorio de evaluaciones, que simula el comportamiento del repositorio real
        evaluacion_repo.promedios_por_criterio.return_value = list(promedios) #configura el Mock para que devuelva la lista de promedios proporcionada cuando se llame al método promedios_por_criterio
        evaluacion_repo.comentarios_aprobados.return_value = []
        return EmpresaService(repo=Mock(), practica_repo=Mock(), evaluacion_repo=evaluacion_repo), evaluacion_repo

    def test_u10_perfil_sin_minimo_no_muestra_puntaje_por_criterio(self):
        servicio, evaluacion_repo = self.servicio()

        perfil = servicio.perfil(Mock(id=1, total_evaluaciones=2))

        self.assertEqual(perfil["puntajes_por_criterio"], []) #verifica que el perfil de la empresa no muestre puntajes por criterio si no se alcanza el mínimo de evaluaciones
        self.assertEqual(perfil["minimo_evaluaciones"], 3)
        evaluacion_repo.promedios_por_criterio.assert_not_called()

    def test_u10_perfil_con_minimo_muestra_puntaje_por_criterio_a_2_decimales(self):
        promedios = [{"criterio_id": 1, "criterio__nombre": "Carga horaria", "promedio": Decimal("3.875")}]
        servicio, evaluacion_repo = self.servicio(promedios) #crea un servicio con un Mock de evaluacion_repo que devuelve los promedios proporcionados

        perfil = servicio.perfil(Mock(id=1, total_evaluaciones=3))

        self.assertEqual( #asserta que el perfil de la empresa muestre los puntajes por criterio correctamente redondeados a 2 decimales
            perfil["puntajes_por_criterio"],
            [{"criterio_id": 1, "nombre": "Carga horaria", "puntaje": 3.88}],
        )
        evaluacion_repo.promedios_por_criterio.assert_called_once_with(1) #verifica que el método promedios_por_criterio del Mock de evaluacion_repo haya sido llamado exactamente una vez con el id de la empresa