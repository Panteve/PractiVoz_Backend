from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from usuarios.permissions import EsAdmin, EsEstudiante

from .serializers import (
    EmpresaCrearSerializer,
    EmpresaEditarSerializer,
    FiltrosSerializer,
    RechazarSerializer,
    RedirigirSerializer,
    serializar_empresa,
)
from .services import EmpresaService


class EmpresaListCreateView(APIView):
    def get_permissions(self):
        # Listar: cualquiera con sesión. Crear: solo estudiantes.
        if self.request.method == "POST":
            return [EsEstudiante()]
        return [IsAuthenticated()]

    def get(self, request):
        filtros = FiltrosSerializer(data=request.query_params)
        filtros.is_valid(raise_exception=True)
        datos = filtros.validated_data
        empresas = EmpresaService().listar(
            request.user,
            texto=datos.get("q"),
            sector=datos.get("sector"),
            ciudad=datos.get("ciudad"),
            estado=datos.get("estado"),
        )
        return Response([serializar_empresa(e, request.user) for e in empresas])

    def post(self, request):
        serializer = EmpresaCrearSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        empresa = EmpresaService().crear(request.user, **serializer.validated_data)
        return Response(serializar_empresa(empresa, request.user), status=201)


class EmpresaDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "PATCH":
            return [EsAdmin()]
        return [IsAuthenticated()]

    def get(self, request, empresa_id):
        empresa = EmpresaService().obtener(request.user, empresa_id)
        return Response(serializar_empresa(empresa, request.user))

    def patch(self, request, empresa_id):
        serializer = EmpresaEditarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        empresa = EmpresaService().editar(empresa_id, **serializer.validated_data)
        return Response(serializar_empresa(empresa, request.user))


class EmpresaAprobarView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, empresa_id):
        empresa = EmpresaService().aprobar(empresa_id)
        return Response(serializar_empresa(empresa, request.user))


class EmpresaRechazarView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, empresa_id):
        serializer = RechazarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        empresa = EmpresaService().rechazar(empresa_id, serializer.validated_data["motivo"])
        return Response(serializar_empresa(empresa, request.user))


class EmpresaRedirigirView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, empresa_id):
        serializer = RedirigirSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        empresa = EmpresaService().redirigir(empresa_id, serializer.validated_data["destino_id"])
        return Response(serializar_empresa(empresa, request.user))


class EmpresaOcultarView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, empresa_id):
        empresa = EmpresaService().ocultar(empresa_id)
        return Response(serializar_empresa(empresa, request.user))


class EmpresaMostrarView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, empresa_id):
        empresa = EmpresaService().mostrar(empresa_id)
        return Response(serializar_empresa(empresa, request.user))
