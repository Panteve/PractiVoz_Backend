from rest_framework import serializers

from ..models import PUNTAJE_MAXIMO, PUNTAJE_MINIMO, Criterio, EstadoComentario, EstadoEvaluacion, Evaluacion
from ..services import MAX_CARACTERES_COMENTARIO

# --- Entrada ---


class PuntajeEntradaSerializer(serializers.Serializer):
    criterio_id = serializers.IntegerField()
    puntaje = serializers.IntegerField(min_value=PUNTAJE_MINIMO, max_value=PUNTAJE_MAXIMO)


class PuntajesField(serializers.ListField):
    """Lista de {criterio_id, puntaje} que se entrega al service como {criterio_id: puntaje}."""

    child = PuntajeEntradaSerializer()

    def to_internal_value(self, data):
        lista = super().to_internal_value(data)
        ids = [item["criterio_id"] for item in lista]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("Cada criterio se puntúa una sola vez")
        return {item["criterio_id"]: item["puntaje"] for item in lista}


class EvaluacionCrearSerializer(serializers.Serializer):
    practica_id = serializers.IntegerField()
    puntajes = PuntajesField(allow_empty=False)
    comentario = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=MAX_CARACTERES_COMENTARIO
    )


class EvaluacionAlDeclararSerializer(serializers.Serializer):
    # Evaluación opcional dentro de POST /api/practicas/: la práctica se toma de esa misma petición
    puntajes = PuntajesField(allow_empty=False)
    comentario = serializers.CharField(
        required=False, allow_blank=True, default="", max_length=MAX_CARACTERES_COMENTARIO
    )


class EvaluacionEditarSerializer(serializers.Serializer):
    puntajes = PuntajesField(required=False, allow_empty=False)
    comentario = serializers.CharField(required=False, allow_blank=True, max_length=MAX_CARACTERES_COMENTARIO)


class RechazarComentarioSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=500)


class FiltrosEvaluacionSerializer(serializers.Serializer):
    empresa = serializers.IntegerField(required=False)
    estado = serializers.ChoiceField(choices=EstadoEvaluacion.choices, required=False)


class FiltrosComentarioSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=EstadoComentario.choices, default=EstadoComentario.PENDIENTE)


class CriterioCrearSerializer(serializers.Serializer):
    nombre = serializers.CharField(min_length=2, max_length=60)
    descripcion = serializers.CharField(required=False, allow_blank=True, default="", max_length=300)
    peso = serializers.IntegerField(min_value=1, max_value=100)
    activo = serializers.BooleanField(required=False, default=True)


class CriterioEditarSerializer(serializers.Serializer):
    nombre = serializers.CharField(required=False, min_length=2, max_length=60)
    descripcion = serializers.CharField(required=False, allow_blank=True, max_length=300)
    peso = serializers.IntegerField(required=False, min_value=1, max_value=100)
    activo = serializers.BooleanField(required=False)


# --- Salida ---


class CriterioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Criterio
        fields = ["id", "nombre", "descripcion", "peso", "activo"]


class PuntajeSerializer(serializers.Serializer):
    criterio_id = serializers.IntegerField()
    criterio_nombre = serializers.CharField(source="criterio.nombre")
    puntaje = serializers.IntegerField()
    # El peso con el que se calculó esta evaluación (puede diferir del peso actual del criterio)
    peso = serializers.IntegerField()


class PracticaResumenSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    empresa_id = serializers.IntegerField()
    empresa_razon_social = serializers.CharField(source="empresa.razon_social")
    fecha_inicio = serializers.DateField()
    fecha_fin = serializers.DateField()
    estado = serializers.CharField()


class EvaluacionSerializer(serializers.ModelSerializer):
    # Sin autor: hacia afuera es anónima, y el admin consulta al autor por otro flujo con motivo
    practica = PracticaResumenSerializer(read_only=True)
    puntaje_total = serializers.DecimalField(max_digits=3, decimal_places=2, coerce_to_string=False)
    puntajes = PuntajeSerializer(many=True, read_only=True)
    comentario = serializers.SerializerMethodField()

    class Meta:
        model = Evaluacion
        fields = ["id", "practica", "estado", "puntaje_total", "puntajes", "comentario", "fecha_creacion", "fecha_actualizacion"]

    def get_comentario(self, evaluacion):
        if not evaluacion.estado_comentario:
            return None
        return {
            "texto": evaluacion.comentario,
            "estado": evaluacion.estado_comentario,
            "motivo_rechazo": evaluacion.motivo_rechazo or None,
        }
