import secrets

# Sustantivo + adjetivo invariable (sirve en masculino y femenino), sin tildes
# para cumplir REGEX_ALIAS. La combinación más larga ocupa 16 caracteres + "_" + 3 dígitos = 20.
SUSTANTIVOS = [
    "Zorro", "Halcon", "Colibri", "Puma", "Condor", "Jaguar", "Buho", "Delfin",
    "Tigre", "Lobo", "Oso", "Ciervo", "Tucan", "Nutria", "Ballena", "Abeja",
    "Garza", "Lince", "Panda", "Koala",
]
ADJETIVOS = [
    "Veloz", "Audaz", "Feliz", "Fuerte", "Noble", "Tenaz", "Sutil", "Leal",
    "Capaz", "Firme", "Valiente", "Alegre", "Libre", "Gentil", "Brillante",
    "Constante", "Paciente", "Sereno",
]
INTENTOS_MAXIMOS = 20


def generar_alias(existe):
    """Devuelve un alias aleatorio que no esté en uso.

    `existe` es una función que recibe un alias y dice si ya está tomado;
    así este módulo no depende del modelo ni del repository.
    """
    for _ in range(INTENTOS_MAXIMOS):
        alias = (
            f"{secrets.choice(SUSTANTIVOS)}{secrets.choice(ADJETIVOS)}"
            f"_{secrets.randbelow(900) + 100}"
        )
        if not existe(alias):
            return alias
    raise RuntimeError("No se pudo generar un alias único")
