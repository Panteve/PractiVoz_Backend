from django.test import TestCase

from usuarios.models import Usuario


class ConexionBDTest(TestCase):
    """Prueba de humo: confirma que Django puede crear la base de datos de pruebas."""

    def test_crea_un_usuario_en_la_bd_de_pruebas(self):
        Usuario.objects.create_user(
            email="humo@uniempresarial.edu.co",
            password="Practica2026!",
            alias="Humo01",
        )
        self.assertEqual(Usuario.objects.count(), 1)
