from rest_framework.response import Response
from rest_framework.views import APIView

from usuarios.permissions import EsAdmin

from .serializers import (
    AutorSerializer,
    ConsultaAutorSerializer,
    ConsultarAutorSerializer,
    FiltrosConsultaSerializer,
)
from .services import AuditoriaService


class ConsultaAutorListCreateView(APIView):
    # Todo el módulo es solo para el admin. No hay PATCH ni DELETE: el registro es de solo lectura.
    permission_classes = [EsAdmin]

    def get(self, request):
        filtros = FiltrosConsultaSerializer(data=request.query_params)
        filtros.is_valid(raise_exception=True)
        datos = filtros.validated_data
        consultas = AuditoriaService().listar(
            admin_id=datos.get("admin"),
            evaluacion_id=datos.get("evaluacion"),
            desde=datos.get("desde"),
            hasta=datos.get("hasta"),
        )
        return Response({"consultas": ConsultaAutorSerializer(consultas, many=True).data})

    def post(self, request):
        # Consultar al autor: exige motivo y deja el registro antes de responder
        serializer = ConsultarAutorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        consulta, autor = AuditoriaService().consultar_autor(request.user, **serializer.validated_data)
        return Response(
            {"consulta": ConsultaAutorSerializer(consulta).data, "autor": AutorSerializer(autor).data},
            status=201,
        )


class ConsultaAutorDetailView(APIView):
    permission_classes = [EsAdmin]

    def get(self, request, consulta_id):
        consulta = AuditoriaService().obtener(consulta_id)
        return Response(ConsultaAutorSerializer(consulta).data)
