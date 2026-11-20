from rest_framework import serializers

from usuarios.models import Rol

from ..models import Empresa, EstadoEmpresa, Sector
from ..services import LIMITE_RANKING_POR_DEFECTO, puntaje_publico
from ..validators import validar_ciudad, validar_nit

# --- Entrada ---


class EmpresaCrearSerializer(serializers.Serializer):
    razon_social = serializers.CharField(max_length=150)
    nit = serializers.CharField(validators=[validar_nit])
    sector = serializers.ChoiceField(choices=Sector.choices)
    ciudad = serializers.CharField(max_length=60, validators=[validar_ciudad])
    descripcion = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_razon_social(self, valor):
        valor = valor.strip()
        if len(valor) < 2:
            raise serializers.ValidationError("La razón social es muy corta")
        return valor

    def validate_ciudad(self, valor):
        return valor.strip()


class EmpresaEditarSerializer(EmpresaCrearSerializer):
    # Mismas reglas que al crear, pero todos los campos son opcionales (PATCH)
    def __init__(self, *args, **kwargs):
        super().__init__(*args, partial=True, **kwargs)


class RechazarSerializer(serializers.Serializer):
    motivo = serializers.CharField(min_length=5, max_length=500)


class RedirigirSerializer(serializers.Serializer):
    destino_id = serializers.IntegerField()


class FiltrosSerializer(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True)
    sector = serializers.ChoiceField(choices=Sector.choices, required=False)
    ciudad = serializers.CharField(required=False, allow_blank=True)
    estado = serializers.ChoiceField(choices=EstadoEmpresa.choices, required=False)


class FiltrosRankingSerializer(serializers.Serializer):
    sector = serializers.ChoiceField(choices=Sector.choices, required=False)
    ciudad = serializers.CharField(required=False, allow_blank=True)
    limite = serializers.IntegerField(
        required=False, min_value=1, max_value=100, default=LIMITE_RANKING_POR_DEFECTO
    )


# --- Salida ---


class EmpresaEnRevisionSerializer(serializers.ModelSerializer):
    """Una empresa por revisión solo muestra su nombre y la etiqueta."""

    class Meta:
        model = Empresa
        fields = ["id", "razon_social", "estado"]


class EmpresaSerializer(serializers.ModelSerializer):
    sector_nombre = serializers.CharField(source="get_sector_display", read_only=True)
    # Solo cuando la consulta trae los agregados (listado, perfil y ranking)
    puntaje = serializers.SerializerMethodField()
    total_evaluaciones = serializers.SerializerMethodField()

    class Meta:
        model = Empresa
        fields = [
            "id", "razon_social", "nit", "sector", "sector_nombre", "ciudad", "descripcion", "estado",
            "puntaje", "total_evaluaciones",
        ]

    def get_puntaje(self, empresa):
        # null si no alcanza el mínimo de evaluaciones
        if not hasattr(empresa, "total_evaluaciones"):
            return None
        valor = puntaje_publico(empresa.puntaje_promedio, empresa.total_evaluaciones)
        return None if valor is None else float(valor)

    def get_total_evaluaciones(self, empresa):
        return getattr(empresa, "total_evaluaciones", None)

    def to_representation(self, empresa):
        datos = super().to_representation(empresa)
        if not hasattr(empresa, "total_evaluaciones"):
            # Respuestas de acciones del admin (aprobar, ocultar...): vienen sin agregados
            datos.pop("puntaje")
            datos.pop("total_evaluaciones")
        return datos


class EmpresaAdminSerializer(EmpresaSerializer):
    class Meta(EmpresaSerializer.Meta):
        fields = EmpresaSerializer.Meta.fields + ["redirigida_a", "motivo_rechazo", "fecha_creacion"]


def serializar_empresa(empresa, usuario):
    """Elige qué tanto mostrar según quién pregunta y el estado de la empresa."""
    if usuario.rol == Rol.ADMIN:
        return EmpresaAdminSerializer(empresa).data
    if empresa.estado == EstadoEmpresa.POR_REVISION:
        # Solo el nombre y la etiqueta: sin puntaje ni comentarios
        return EmpresaEnRevisionSerializer(empresa).data
    return EmpresaSerializer(empresa).data
