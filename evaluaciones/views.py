from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from usuarios.permissions import EsAdmin, EsEstudiante

from .serializers import (
    CriterioCrearSerializer,
    CriterioEditarSerializer,
    CriterioSerializer,
    EvaluacionCrearSerializer,
    EvaluacionEditarSerializer,
    EvaluacionSerializer,
    FiltrosComentarioSerializer,
    FiltrosEvaluacionSerializer,
    RechazarComentarioSerializer,
)
from .services import CriterioService, EvaluacionService

# --- Criterios ---


class CriterioListCreateView(APIView):
    def get_permissions(self):
        # Consultar: cualquiera con sesión (el estudiante ve solo los activos). Crear: admin.
        if self.request.method == "POST":
            return [EsAdmin()]
        return [IsAuthenticated()]

    def get(self, request):
        service = CriterioService()
        return Response({
            "criterios": CriterioSerializer(service.listar(request.user), many=True).data,
            "suma_pesos_activos": service.suma_pesos_activos(),
        })

    def post(self, request):
        serializer = CriterioCrearSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        criterio = CriterioService().crear(**serializer.validated_data)
        return Response(CriterioSerializer(criterio).data, status=201)


class CriterioDetailView(APIView):
    permission_classes = [EsAdmin]

    def patch(self, request, criterio_id):
        serializer = CriterioEditarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        criterio = CriterioService().editar(criterio_id, **serializer.validated_data)
        return Response(CriterioSerializer(criterio).data)


# --- Evaluaciones ---


class EvaluacionListCreateView(APIView):
    def get_permissions(self):
        # Listar: estudiante (las suyas) o admin (todas). Crear: solo estudiantes.
        if self.request.method == "POST":
            return [EsEstudiante()]
        return [IsAuthenticated()]

    def get(self, request):
        filtros = FiltrosEvaluacionSerializer(data=request.query_params)
        filtros.is_valid(raise_exception=True)
        evaluaciones = EvaluacionService().listar(
            request.user,
            empresa_id=filtros.validated_data.get("empresa"),
            estado=filtros.validated_data.get("estado"),
        )
        return Response({"evaluaciones": EvaluacionSerializer(evaluaciones, many=True).data})

    def post(self, request):
        serializer = EvaluacionCrearSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        evaluacion = EvaluacionService().crear(request.user, **serializer.validated_data)
        return Response(EvaluacionSerializer(evaluacion).data, status=201)


class EvaluacionDetailView(APIView):
    def get_permissions(self):
        # Ver: el autor o el admin (el service decide). Editar: solo el autor.
        if self.request.method == "PATCH":
            return [EsEstudiante()]
        return [IsAuthenticated()]

    def get(self, request, evaluacion_id):
        evaluacion = EvaluacionService().obtener(request.user, evaluacion_id)
        return Response(EvaluacionSerializer(evaluacion).data)

    def patch(self, request, evaluacion_id):
        serializer = EvaluacionEditarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        evaluacion = EvaluacionService().editar(request.user, evaluacion_id, **serializer.validated_data)
        return Response(EvaluacionSerializer(evaluacion).data)


class _AccionView(APIView):
    """Acción sin cuerpo sobre una evaluación: llama al método `accion` del service."""

    accion = None
    del_estudiante = False

    def post(self, request, evaluacion_id):
        metodo = getattr(EvaluacionService(), self.accion)
        if self.del_estudiante:
            evaluacion = metodo(request.user, evaluacion_id)
        else:
            evaluacion = metodo(evaluacion_id)
        return Response(EvaluacionSerializer(evaluacion).data)


class EvaluacionRetirarView(_AccionView):
    permission_classes = [EsEstudiante]
    accion = "retirar"
    del_estudiante = True


class EvaluacionPublicarView(_AccionView):
    permission_classes = [EsEstudiante]
    accion = "publicar"
    del_estudiante = True


class EvaluacionOcultarView(_AccionView):
    permission_classes = [EsAdmin]
    accion = "ocultar"


# --- Comentarios ---


class ComentarioRetirarView(_AccionView):
    permission_classes = [EsEstudiante]
    accion = "retirar_comentario"
    del_estudiante = True


class ComentarioAprobarView(_AccionView):
    permission_classes = [EsAdmin]
    accion = "aprobar_comentario"


class ComentarioOcultarView(_AccionView):
    permission_classes = [EsAdmin]
    accion = "ocultar_comentario"


class ComentarioRechazarView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, evaluacion_id):
        serializer = RechazarComentarioSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        evaluacion = EvaluacionService().rechazar_comentario(evaluacion_id, serializer.validated_data["motivo"])
        return Response(EvaluacionSerializer(evaluacion).data)


class ComentarioModeracionView(APIView):
    # Cola de moderación del admin; por defecto, los pendientes
    permission_classes = [EsAdmin]

    def get(self, request):
        filtros = FiltrosComentarioSerializer(data=request.query_params)
        filtros.is_valid(raise_exception=True)
        evaluaciones = EvaluacionService().listar_comentarios(filtros.validated_data["estado"])
        return Response({"evaluaciones": EvaluacionSerializer(evaluaciones, many=True).data})
