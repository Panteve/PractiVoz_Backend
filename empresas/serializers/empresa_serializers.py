from rest_framework import serializers

from usuarios.models import Rol

from ..models import Empresa, EstadoEmpresa, Sector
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


# --- Salida ---


class EmpresaEnRevisionSerializer(serializers.ModelSerializer):
    """Una empresa por revisión solo muestra su nombre y la etiqueta."""

    class Meta:
        model = Empresa
        fields = ["id", "razon_social", "estado"]


class EmpresaSerializer(serializers.ModelSerializer):
    sector_nombre = serializers.CharField(source="get_sector_display", read_only=True)

    class Meta:
        model = Empresa
        fields = ["id", "razon_social", "nit", "sector", "sector_nombre", "ciudad", "descripcion", "estado"]


class EmpresaAdminSerializer(EmpresaSerializer):
    class Meta(EmpresaSerializer.Meta):
        fields = EmpresaSerializer.Meta.fields + ["redirigida_a", "motivo_rechazo", "fecha_creacion"]


def serializar_empresa(empresa, usuario):
    """Elige qué tanto mostrar según quién pregunta y el estado de la empresa."""
    if usuario.rol == Rol.ADMIN:
        return EmpresaAdminSerializer(empresa).data
    if empresa.estado == EstadoEmpresa.POR_REVISION:
        return EmpresaEnRevisionSerializer(empresa).data
    return EmpresaSerializer(empresa).data
