import re

from django.core.exceptions import ValidationError

REGEX_CORREO = re.compile(r"[a-z0-9._%+-]+@uniempresarial\.edu\.co", re.IGNORECASE)
REGEX_ALIAS = re.compile(r"[A-Za-z][A-Za-z0-9_]{2,19}")
REGEX_PASSWORD = re.compile(r"(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^\w\s]).{8,64}")


def validar_correo_institucional(valor):
    if not REGEX_CORREO.fullmatch(valor):
        raise ValidationError("Debe ser un correo institucional @uniempresarial.edu.co")


def validar_alias(valor):
    if not REGEX_ALIAS.fullmatch(valor):
        raise ValidationError(
            "El alias debe tener entre 3 y 20 caracteres, empezar con letra "
            "y usar solo letras, números y guion bajo"
        )


def validar_password(valor):
    if not REGEX_PASSWORD.fullmatch(valor):
        raise ValidationError(
            "La contraseña debe tener entre 8 y 64 caracteres, con mayúscula, "
            "minúscula, número y un carácter especial"
        )