"""Pruebas unitarias de EmpresaService (U9 y U10).

Los repositorios se reemplazan por Mock: ninguna prueba toca la base de datos.
"""
from decimal import Decimal
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from common.exceptions import NoEncontradoError, ReglaNegocioError
from empresas.models import EstadoEmpresa
from empresas.services import MIN_EVALUACIONES_PARA_PUNTAJE, EmpresaService
from empresas.services.empresa_service import puntaje_publico


def empresa(id, estado):
    return Mock(id=id, estado=estado, redirigida_a=None)


def crear_servicio(empresas): 
    """Servicio cuyo repositorio devuelve las empresas indicadas ({id: empresa})."""
    repo = Mock()
    repo.obtener_por_id.side_effect = lambda empresa_id: empresas.get(empresa_id)
    repo.guardar.side_effect = lambda e: e
    practica_repo = Mock()
    servicio = EmpresaService(repo=repo, practica_repo=practica_repo, evaluacion_repo=Mock())
    return servicio, repo, practica_repo


# --- U9: redirigir una empresa exige un destino visible y distinto de ella misma ---
# transaction.atomic() abriría una conexión real; en una prueba unitaria se reemplaza.
@patch("empresas.services.empresa_service.transaction")
class RedirigirEmpresaTests(SimpleTestCase):
    def test_u9_redirige_hacia_una_empresa_visible(self, _transaction): #testea que la empresa duplicada queda oculta y que se mueve la práctica
        duplicada = empresa(1, EstadoEmpresa.POR_REVISION)
        real = empresa(2, EstadoEmpresa.VISIBLE)
        servicio, repo, practica_repo = crear_servicio({1: duplicada, 2: real}) #crea un servicio con dos empresas: una duplicada y una real

        resultado = servicio.redirigir(1, 2)

        self.assertEqual(resultado.estado, EstadoEmpresa.OCULTA)
        self.assertIs(resultado.redirigida_a, real)
        practica_repo.mover_a_empresa.assert_called_once_with(1, 2)
        repo.guardar.assert_called_once_with(duplicada) #guarda la empresa duplicada con el estado oculto y redirigida a la real

    def test_u9_rechaza_redirigir_una_empresa_hacia_si_misma(self, _transaction): #recibe una empresa y un destino con el mismo id, lo que genera un error de negocio
        servicio, repo, practica_repo = crear_servicio({1: empresa(1, EstadoEmpresa.POR_REVISION)})

        with self.assertRaises(ReglaNegocioError) as ctx: #with assertRaises verifica que se lance una excepción de tipo ReglaNegocioError
            servicio.redirigir(1, 1)#redirige la empresa 1 hacia sí misma, lo que genera un error de negocio

        self.assertIn("sí misma", ctx.exception.mensaje)
        practica_repo.mover_a_empresa.assert_not_called()
        repo.guardar.assert_not_called()

    def test_u9_rechaza_un_destino_que_no_esta_visible(self, _transaction):
        for estado in (EstadoEmpresa.POR_REVISION, EstadoEmpresa.OCULTA): #itera sobre los estados de empresa que no son visibles
            with self.subTest(estado_destino=estado): #subtest para cada estado de destino, lo que permite ver cuál estado generó el error
                servicio, repo, practica_repo = crear_servicio(
                    {1: empresa(1, EstadoEmpresa.POR_REVISION), 2: empresa(2, estado)}
                )

                with self.assertRaises(ReglaNegocioError) as ctx:
                    servicio.redirigir(1, 2)

                self.assertIn("visible", ctx.exception.mensaje)
                practica_repo.mover_a_empresa.assert_not_called() #verifica que no se haya llamado al método mover_a_empresa
                repo.guardar.assert_not_called() #verifica que no se haya llamado al método guardar del repositorio, ya que la operación no se realizó debido al error de negocio

    def test_u9_rechaza_un_destino_que_no_existe(self, _transaction):
        servicio, repo, practica_repo = crear_servicio({1: empresa(1, EstadoEmpresa.POR_REVISION)}) #crea un servicio con una empresa duplicada y ninguna empresa visible

        with self.assertRaises(NoEncontradoError) as ctx:
            servicio.redirigir(1, 99) #intenta redirigir la empresa 1 hacia una empresa con id 99, que no existe en el repositorio

        self.assertIn("destino", ctx.exception.mensaje)
        practica_repo.mover_a_empresa.assert_not_called()

    def test_u9_solo_se_redirige_una_empresa_por_revision(self, _transaction):
        servicio, _repo, practica_repo = crear_servicio(
            {1: empresa(1, EstadoEmpresa.VISIBLE), 2: empresa(2, EstadoEmpresa.VISIBLE)}
        )

        with self.assertRaises(ReglaNegocioError):
            servicio.redirigir(1, 2) #intenta redirigir una empresa visible hacia otra empresa visible, lo que genera un error de negocio

        practica_repo.mover_a_empresa.assert_not_called()


# --- U10: el puntaje solo se publica con el mínimo de evaluaciones y a 2 decimales ---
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