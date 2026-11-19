import re

from django.core.exceptions import ValidationError

# Letras (con tildes y ñ), números, espacios y signos básicos: "Desarrollador Jr. (Backend)"
REGEX_CARGO = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9][A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 .,()/&'-]{1,99}")


def validar_cargo(valor):
    if not REGEX_CARGO.fullmatch(valor):
        raise ValidationError(
            "El cargo debe tener entre 2 y 100 caracteres: letras, números, espacios y . , ( ) / & ' -"
        )
