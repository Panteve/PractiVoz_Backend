"""Pruebas unitarias de registro (U11): UsuarioService y validadores.

Reparto de responsabilidades que se prueba aquí:
- "correo ya registrado" es regla de negocio  -> UsuarioService (con repositorio Mock)
- "correo no institucional" y "contraseña débil" son de formato -> validadores
  (y se comprueba además que el RegistroSerializer los rechaza antes de llegar al service)
Ninguna prueba toca la base de datos.
"""
from unittest.mock import Mock

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from common.exceptions import ReglaNegocioError
from usuarios.serializers import RegistroSerializer
from usuarios.services import UsuarioService
from usuarios.validators import validar_alias, validar_correo_institucional, validar_password

CORREO_OK = "ana@uniempresarial.edu.co"
PASSWORD_OK = "Clave#1234" # contraseña que cumple con los requisitos de longitud, mayúsculas, minúsculas, números y caracteres especiales


def repo_falso(email_existe=False): #crea un Mock para el repositorio de usuarios, configurando el método existe_email para devolver el valor de email_existe y el método existe_alias para devolver False (el alias generado nunca choca)
    repo = Mock()
    repo.existe_email.return_value = email_existe
    repo.existe_alias.return_value = False  # el alias generado nunca choca
    return repo


class CorreoYaRegistradoTests(SimpleTestCase): #clase de prueba para verificar que el servicio de usuario rechaza un correo ya registrado
    def test_u11_rechaza_un_correo_ya_registrado(self):
        repo = repo_falso(email_existe=True)

        with self.assertRaises(ReglaNegocioError) as ctx:
            UsuarioService(repo).registrar_estudiante(CORREO_OK, PASSWORD_OK)

        self.assertEqual(ctx.exception.mensaje, "Ese correo ya está registrado") #asserta que el mensaje de la excepción sea el esperado
        self.assertEqual(ctx.exception.status_code, 400)
        repo.existe_email.assert_called_once_with(CORREO_OK)
        repo.crear_estudiante.assert_not_called()

    def test_u11_registra_un_correo_nuevo_con_alias_generado_valido(self): #clase de prueba para verificar que el servicio de usuario registra un correo nuevo con un alias generado válido
        repo = repo_falso(email_existe=False)

        UsuarioService(repo).registrar_estudiante(CORREO_OK, PASSWORD_OK) #llama al método registrar_estudiante del servicio de usuario con un correo y contraseña válidos

        repo.crear_estudiante.assert_called_once()
        datos = repo.crear_estudiante.call_args.kwargs
        self.assertEqual(datos["email"], CORREO_OK)
        self.assertEqual(datos["password"], PASSWORD_OK)
        validar_alias(datos["alias"])  # no lanza: el alias cumple las reglas


class CorreoInstitucionalTests(SimpleTestCase):
    def test_u11_acepta_correos_institucionales(self):
        for correo in ("ana@uniempresarial.edu.co", "ana.perez+01@uniempresarial.edu.co", "ANA@UNIEMPRESARIAL.EDU.CO"):
            with self.subTest(correo=correo):
                validar_correo_institucional(correo)  # no lanza

    def test_u11_rechaza_correos_no_institucionales(self): #clase de prueba para verificar que el validador de correo institucional rechaza correos no institucionales
        invalidos = [
            "ana@gmail.com",
            "ana@uniempresarial.edu.com",
            "ana@uniempresarial.com",
            "ana@sub.uniempresarial.edu.co",
            "ana@uniempresarial.edu.co.evil.com",
            "ana@xuniempresarial.edu.co",
            "@uniempresarial.edu.co",
            "uniempresarial.edu.co",
            "",
        ]
        for correo in invalidos: #itera sobre una lista de correos no institucionales y verifica que el validador de correo institucional los rechaza
            with self.subTest(correo=correo):
                with self.assertRaises(ValidationError):
                    validar_correo_institucional(correo)


class PasswordTests(SimpleTestCase): #clase de prueba para verificar que el validador de contraseñas acepta contraseñas fuertes y rechaza contraseñas débiles
    def test_u11_acepta_contrasenas_fuertes(self):
        for password in ("Clave#1234", "Abcde#1a", "Aa1!" + "x" * 60):  # 8 y 64 caracteres: los límites
            with self.subTest(longitud=len(password)):
                validar_password(password)  # no lanza

    def test_u11_rechaza_contrasenas_debiles(self): #clase de prueba para verificar que el validador de contraseñas rechaza contraseñas débiles
        debiles = {
            "sin mayúscula": "clave#1234",
            "sin minúscula": "CLAVE#1234",
            "sin número": "Clave#abcd",
            "sin carácter especial": "Clave12345",
            "solo espacio como especial": "Clave 1234",
            "7 caracteres": "Ab#1234",
            "65 caracteres": "Aa1!" + "x" * 61,
            "vacía": "",
        }
        for motivo, password in debiles.items(): #itera sobre un diccionario de contraseñas débiles y verifica que el validador de contraseñas las rechaza, mostrando el motivo correspondiente
            with self.subTest(motivo=motivo):
                with self.assertRaises(ValidationError):
                    validar_password(password)


class RegistroSerializerTests(SimpleTestCase): #clase de prueba para verificar que el serializer de registro rechaza correos no institucionales y contraseñas débiles, y acepta datos válidos
    #El serializer es la puerta del registro: el service ni se entera si el formato falla.

    def test_u11_rechaza_correo_no_institucional(self): #clase de prueba para verificar que el serializer de registro rechaza correos no institucionales
        serializer = RegistroSerializer(data={"email": "ana@gmail.com", "password": PASSWORD_OK})
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)
        self.assertNotIn("password", serializer.errors)

    def test_u11_rechaza_contrasena_debil(self): #clase de prueba para verificar que el serializer de registro rechaza contraseñas débiles
        serializer = RegistroSerializer(data={"email": CORREO_OK, "password": "clave"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("password", serializer.errors)
        self.assertNotIn("email", serializer.errors)

    def test_u11_acepta_datos_validos_y_guarda_el_correo_en_minusculas(self): #clase de prueba para verificar que el serializer de registro acepta datos válidos y guarda el correo en minúsculas
        serializer = RegistroSerializer(data={"email": "ANA@UniEmpresarial.edu.co", "password": PASSWORD_OK})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["email"], "ana@uniempresarial.edu.co")