from django.db import IntegrityError

from common.exceptions import ReglaNegocioError

from ..models import Usuario


class UsuarioRepository:
    def obtener_por_id(self, usuario_id):
        return Usuario.objects.filter(pk=usuario_id).first()

    def existe_email(self, email):
        return Usuario.objects.filter(email__iexact=email).exists()

    def existe_alias(self, alias, excluir_id=None):
        consulta = Usuario.objects.filter(alias__iexact=alias)
        if excluir_id is not None:
            consulta = consulta.exclude(pk=excluir_id)
        return consulta.exists()

    def crear_estudiante(self, email, alias, password):
        try:
            return Usuario.objects.create_user(email=email, password=password, alias=alias)
        except IntegrityError:
            # Dos registros simultáneos pasaron el chequeo del service: la BD decide
            raise ReglaNegocioError("El correo o el alias ya están registrados")

    def listar(self):
        # Aquí se ven también las cuentas suspendidas: el admin debe poder reactivarlas
        return Usuario.objects.all().order_by("-date_joined")

    def guardar(self, usuario):
        usuario.save()
        return usuario

    def cambiar_estado(self, usuario, activo):
        usuario.is_active = activo
        usuario.save(update_fields=["is_active"])
        return usuario