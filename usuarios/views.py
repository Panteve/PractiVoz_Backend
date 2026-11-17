from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from common.exceptions import ReglaNegocioError

from .permissions import EsAdmin
from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    PerfilUpdateSerializer,
    RegistroSerializer,
    UsuarioSerializer,
)
from .services import UsuarioService


class RegistroView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegistroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = UsuarioService().registrar_estudiante(**serializer.validated_data)
        return Response(UsuarioSerializer(usuario).data, status=201)


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer


class LogoutView(APIView):
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            RefreshToken(serializer.validated_data["refresh"]).blacklist()
        except TokenError:
            raise ReglaNegocioError("Token inválido o ya utilizado")
        return Response(status=204)


class MiPerfilView(APIView):
    def get(self, request):
        return Response(UsuarioSerializer(request.user).data)

    def patch(self, request):
        serializer = PerfilUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = UsuarioService().actualizar_perfil(request.user, **serializer.validated_data)
        return Response(UsuarioSerializer(usuario).data)


class UsuarioListView(APIView):
    permission_classes = [EsAdmin]

    def get(self, request):
        usuarios = UsuarioService().listar()
        return Response(UsuarioSerializer(usuarios, many=True).data)


class UsuarioSuspenderView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, usuario_id):
        usuario = UsuarioService().suspender(request.user, usuario_id)
        return Response(UsuarioSerializer(usuario).data)


class UsuarioReactivarView(APIView):
    permission_classes = [EsAdmin]

    def post(self, request, usuario_id):
        usuario = UsuarioService().reactivar(usuario_id)
        return Response(UsuarioSerializer(usuario).data)