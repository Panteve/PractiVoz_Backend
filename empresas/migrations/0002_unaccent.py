from django.contrib.postgres.operations import UnaccentExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Activa la extensión unaccent de PostgreSQL para buscar sin importar las tildes
    ("logistica" encuentra "Logística"). Desde PostgreSQL 13 es una extensión confiable:
    la puede crear el dueño de la base sin ser superusuario."""

    dependencies = [
        ("empresas", "0001_initial"),
    ]

    operations = [
        UnaccentExtension(),
    ]
