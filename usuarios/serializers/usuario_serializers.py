from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from ..models import Usuario
from ..validators import validar_correo_institucional, validar_password


class RegistroSerializer(serializers.Serializer):
    email = serializers.EmailField(validators=[validar_correo_institucional])
    password = serializers.CharField(write_only=True, validators=[validar_password])

    def validate_email(self, valor):
        return valor.lower()


class PerfilUpdateSerializer(serializers.Serializer):
    # El alias no se edita: lo asigna el sistema. Aquí solo se cambia la contraseña.
    password = serializers.CharField(write_only=True, validators=[validar_password])
    password_actual = serializers.CharField(write_only=True)


class UsuarioSerializer(serializers.ModelSerializer):
    estado = serializers.CharField(read_only=True)

    class Meta:
        model = Usuario
        fields = ["id", "email", "alias", "rol", "estado", "date_joined"]


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, usuario):
        token = super().get_token(usuario)
        token["rol"] = usuario.rol
        token["alias"] = usuario.alias
        return token


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()