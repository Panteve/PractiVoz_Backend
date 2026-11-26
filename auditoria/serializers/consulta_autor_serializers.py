from rest_framework import serializers

from ..models import MOTIVO_MAX, MOTIVO_MIN, ConsultaAutor

# --- Entrada ---


class ConsultarAutorSerializer(serializers.Serializer):
    evaluacion_id = serializers.IntegerField()
    motivo = serializers.CharField(min_length=MOTIVO_MIN, max_length=MOTIVO_MAX)


class FiltrosConsultaSerializer(serializers.Serializer):
    admin = serializers.IntegerField(required=False)
    evaluacion = serializers.IntegerField(required=False)
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)

    def validate(self, datos):
        if "desde" in datos and "hasta" in datos and datos["hasta"] < datos["desde"]:
            raise serializers.ValidationError("La fecha 'hasta' no puede ser anterior a 'desde'")
        return datos


# --- Salida ---


class ConsultaAutorSerializer(serializers.ModelSerializer):
    """Una entrada del registro. No incluye al autor: el registro no puede servir para saltarse la consulta."""

    admin = serializers.SerializerMethodField()
    evaluacion = serializers.SerializerMethodField()

    class Meta:
        model = ConsultaAutor
        fields = ["id", "fecha", "motivo", "admin", "evaluacion"]

    def get_admin(self, consulta):
        return {"id": consulta.admin_id, "alias": consulta.admin.alias}

    def get_evaluacion(self, consulta):
        empresa = consulta.evaluacion.practica.empresa
        return {"id": consulta.evaluacion_id, "empresa_id": empresa.id, "empresa_razon_social": empresa.razon_social}


class AutorSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    alias = serializers.CharField()
    email = serializers.EmailField()
    estado = serializers.CharField()
