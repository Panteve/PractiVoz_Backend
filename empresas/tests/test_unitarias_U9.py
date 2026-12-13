"""Pruebas unitarias de EmpresaService (U9).

Los repositorios se reemplazan por Mock: ninguna prueba toca la base de datos.
"""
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