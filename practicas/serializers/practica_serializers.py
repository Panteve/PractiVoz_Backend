from rest_framework import serializers

from empresas.serializers import EmpresaCrearSerializer
from evaluaciones.serializers import EvaluacionAlDeclararSerializer
from usuarios.models import Rol

from ..models import EstadoPractica, Practica
from ..validators import validar_cargo

# --- Entrada ---


class PracticaDeclararSerializer(serializers.Serializer):
    # Una de las dos: empresa existente o empresa nueva (queda por revisión)
    empresa_id = serializers.IntegerField(required=False)
    empresa_nueva = EmpresaCrearSerializer(required=False)
    fecha_inicio = serializers.DateField()
    fecha_fin = serializers.DateField()
    cargo = serializers.CharField(required=False, allow_blank=True, default="", validators=[validar_cargo])
    # Opcional: si la práctica ya cumple el tiempo, se puede evaluar en el mismo paso
    evaluacion = EvaluacionAlDeclararSerializer(required=False)

    def validate(self, datos):
        tiene_id = "empresa_id" in datos
        tiene_nueva = "empresa_nueva" in datos
        if tiene_id == tiene_nueva:
            raise serializers.ValidationError("Envía empresa_id o empresa_nueva, pero no ambos")
        return datos

    def validate_cargo(self, valor):
        return valor.strip()


class PracticaEditarSerializer(serializers.Serializer):
    # La empresa no se edita: para cambiarla se anula y se declara otra
    fecha_inicio = serializers.DateField(required=False)
    fecha_fin = serializers.DateField(required=False)
    cargo = serializers.CharField(required=False, allow_blank=True, validators=[validar_cargo])


class FiltrosPracticaSerializer(serializers.Serializer):
    empresa = serializers.IntegerField(required=False)
    estado = serializers.ChoiceField(choices=EstadoPractica.choices, required=False)


# --- Salida ---


class EmpresaResumenSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    razon_social = serializers.CharField()
    estado = serializers.CharField()


class PracticaSerializer(serializers.ModelSerializer):
    empresa = EmpresaResumenSerializer(read_only=True)
    puede_evaluar = serializers.SerializerMethodField()
    # Indicador de "ya evaluada": id de su evaluación, o null si todavía no tiene
    evaluacion_id = serializers.SerializerMethodField()

    class Meta:
        model = Practica
        fields = ["id", "empresa", "fecha_inicio", "fecha_fin", "cargo", "estado", "puede_evaluar", "evaluacion_id", "fecha_creacion"]

    def get_puede_evaluar(self, practica):
        return self.context["service"].puede_evaluar(practica)

    def get_evaluacion_id(self, practica):
        evaluacion = getattr(practica, "evaluacion", None)
        return evaluacion.id if evaluacion else None


class PracticaAdminSerializer(PracticaSerializer):
    # El admin ve solo el alias del estudiante, igual que cualquier usuario
    estudiante_alias = serializers.CharField(source="estudiante.alias", read_only=True)

    class Meta(PracticaSerializer.Meta):
        fields = PracticaSerializer.Meta.fields + ["estudiante_alias", "fecha_anulacion"]


def serializar_practica(practica, usuario, service, many=False):
    clase = PracticaAdminSerializer if usuario.rol == Rol.ADMIN else PracticaSerializer
    return clase(practica, many=many, context={"service": service}).data
