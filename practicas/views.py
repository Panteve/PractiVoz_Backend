from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from usuarios.models import Rol
from evaluaciones.services import EvaluacionService
from usuarios.permissions import EsEstudiante

from .serializers import (
    FiltrosPracticaSerializer,
    PracticaDeclararSerializer,
    PracticaEditarSerializer,
    serializar_practica,
)
from .services import PracticaService


class PracticaListCreateView(APIView):
    def get_permissions(self):
        # Listar: estudiante (las suyas) o admin (todas). Declarar: solo estudiantes.
        if self.request.method == "POST":
            return [EsEstudiante()]
        return [IsAuthenticated()]

    def get(self, request):
        filtros = FiltrosPracticaSerializer(data=request.query_params)
        filtros.is_valid(raise_exception=True)
        service = PracticaService()
        practicas = service.listar(
            request.user,
            empresa_id=filtros.validated_data.get("empresa"),
            estado=filtros.validated_data.get("estado"),
        )
        respuesta = {"practicas": serializar_practica(practicas, request.user, service, many=True)}
        if request.user.rol == Rol.ESTUDIANTE:
            # Para la pantalla "Mis prácticas": cuántos cupos lleva de los 3
            respuesta["cupos"] = service.cupos(request.user)
        return Response(respuesta)

    def post(self, request):
        serializer = PracticaDeclararSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        datos = dict(serializer.validated_data)
        evaluacion = datos.pop("evaluacion", None)
        service = PracticaService()
        if evaluacion is None:
            practica = service.declarar(request.user, **datos)
        else:
            # Todo o nada: si la evaluación no procede, la práctica tampoco se guarda
            practica = EvaluacionService(practica_service=service).declarar_y_evaluar(
                request.user, **evaluacion, **datos
            )
        return Response(serializar_practica(practica, request.user, service), status=201)


class PracticaDetailView(APIView):
    def get_permissions(self):
        # Ver: el dueño o el admin (el service decide). Editar: solo el dueño, que es estudiante.
        if self.request.method == "PATCH":
            return [EsEstudiante()]
        return [IsAuthenticated()]

    def get(self, request, practica_id):
        service = PracticaService()
        practica = service.obtener(request.user, practica_id)
        return Response(serializar_practica(practica, request.user, service))

    def patch(self, request, practica_id):
        serializer = PracticaEditarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = PracticaService()
        practica = service.editar(request.user, practica_id, **serializer.validated_data)
        return Response(serializar_practica(practica, request.user, service))


class PracticaAnularView(APIView):
    # El estudiante anula las suyas y el admin cualquiera; el service lo controla
    permission_classes = [IsAuthenticated]

    def post(self, request, practica_id):
        service = PracticaService()
        practica = service.anular(request.user, practica_id)
        return Response(serializar_practica(practica, request.user, service))
