from datetime import date
from unittest.mock import Mock

from empresas.models import EstadoEmpresa
from practicas.services import PracticaService

HOY = date(2026, 6, 15)


def crear_servicio(repo=None, empresa_repo=None):
    """PracticaService con repositorios simulados y fecha fija."""
    return PracticaService(
        repo=repo or Mock(),
        empresa_repo=empresa_repo or Mock(),
        empresa_service=Mock(),
        hoy=HOY,
    )


def repo_con_cupo(activas=0, solapa=False):
    repo = Mock()
    repo.contar_activas.return_value = activas
    repo.existe_solapamiento.return_value = solapa
    return repo


def empresa_repo_con_empresa_visible():
    empresa_repo = Mock()
    empresa_repo.obtener_por_id.return_value = Mock(estado=EstadoEmpresa.VISIBLE)
    return empresa_repo