from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from ..models import Usuario
from ..validators import validar_alias, validar_correo_institucional, validar_password


class RegistroSerializer(serializers.Serializer):
    email = serializers.EmailField(validators=[validar_correo_institucional])
    alias = serializers.CharField(validators=[validar_alias])
    password = serializers.CharField(write_only=True, validators=[validar_password])

    def validate_email(self, valor):
        return valor.lower()


class PerfilUpdateSerializer(serializers.Serializer):
    alias = serializers.CharField(required=False, validators=[validar_alias])
    password = serializers.CharField(required=False, write_only=True, validators=[validar_password])
    password_actual = serializers.CharField(required=False, write_only=True)

    def validate(self, datos):
        if "password" in datos and "password_actual" not in datos:
            raise serializers.ValidationError(
                {"password_actual": "Debes enviar tu contraseña actual para cambiarla"}
            )
        return datos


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