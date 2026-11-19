import re

from django.core.exceptions import ValidationError

# NIT colombiano: 9 dígitos, guion y dígito de verificación (ej. 900123456-7)
REGEX_NIT = re.compile(r"\d{9}-\d")
# Letras (con tildes y ñ), espacios, punto, apóstrofo y guion
REGEX_CIUDAD = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ .'-]{1,59}")


def validar_nit(valor):
    if not REGEX_NIT.fullmatch(valor):
        raise ValidationError("El NIT debe tener 9 dígitos, un guion y el dígito de verificación (ej. 900123456-7)")


def validar_ciudad(valor):
    if not REGEX_CIUDAD.fullmatch(valor):
        raise ValidationError("La ciudad solo puede tener letras, espacios y los signos . ' -")
