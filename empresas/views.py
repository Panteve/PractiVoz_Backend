from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from usuarios.models import Rol
from usuarios.permissions import EsAdmin

from .serializers import (
    EmpresaEditarSerializer,
    FiltrosRankingSerializer,
    FiltrosSerializer,
    RechazarSerializer,
    RedirigirSerializer,
    serializar_empresa,
)
from .models import EstadoEmpresa
from .services import MIN_EVALUACIONES_PARA_PUNTAJE, EmpresaService


class EmpresaListView(APIView):
    # Las empresas nuevas no se crean aquí: nacen al declarar una práctica (POST /api/practicas/)
    permission_classes = [IsAuthenticated]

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


class EmpresaRankingView(APIView):
    # Empresas visibles con al menos el mínimo de evaluaciones, de mayor a menor puntaje
    permission_classes = [IsAuthenticated]

    def get(self, request):
        filtros = FiltrosRankingSerializer(data=request.query_params)
        filtros.is_valid(raise_exception=True)
        datos = filtros.validated_data
        empresas = EmpresaService().ranking(
            sector=datos.get("sector"), ciudad=datos.get("ciudad"), limite=datos["limite"]
        )
        ranking = [
            {"posicion": posicion, **serializar_empresa(empresa, request.user)}
            for posicion, empresa in enumerate(empresas, start=1)
        ]
        return Response({"ranking": ranking, "minimo_evaluaciones": MIN_EVALUACIONES_PARA_PUNTAJE})


class EmpresaDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "PATCH":
            return [EsAdmin()]
        return [IsAuthenticated()]

    def get(self, request, empresa_id):
        service = EmpresaService()
        empresa = service.obtener(request.user, empresa_id)
        datos = serializar_empresa(empresa, request.user)
        # Perfil: una empresa por revisión solo muestra su nombre (salvo para el admin)
        if request.user.rol == Rol.ADMIN or empresa.estado != EstadoEmpresa.POR_REVISION:
            datos.update(service.perfil(empresa))
        return Response(datos)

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
