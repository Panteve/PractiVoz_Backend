from common.exceptions import NoEncontradoError, ReglaNegocioError

from ..repositories import UsuarioRepository


class UsuarioService:
    def __init__(self, repo=None):
        self.repo = repo or UsuarioRepository()

    def registrar_estudiante(self, email, alias, password):
        if self.repo.existe_email(email):
            raise ReglaNegocioError("Ese correo ya está registrado")
        if self.repo.existe_alias(alias):
            raise ReglaNegocioError("Ese alias ya está en uso")
        return self.repo.crear_estudiante(email=email, alias=alias, password=password)

    def actualizar_perfil(self, usuario, alias=None, password=None, password_actual=None):
        if alias is not None:
            if self.repo.existe_alias(alias, excluir_id=usuario.id):
                raise ReglaNegocioError("Ese alias ya está en uso")
            usuario.alias = alias
        if password is not None:
            if not usuario.check_password(password_actual or ""):
                raise ReglaNegocioError("La contraseña actual no es correcta")
            usuario.set_password(password)
        return self.repo.guardar(usuario)

    def listar(self):
        return self.repo.listar()

    def suspender(self, admin, usuario_id):
        usuario = self._obtener(usuario_id)
        if usuario.id == admin.id:
            raise ReglaNegocioError("No puedes suspender tu propia cuenta")
        if not usuario.is_active:
            raise ReglaNegocioError("La cuenta ya está suspendida")
        return self.repo.cambiar_estado(usuario, False)

    def reactivar(self, usuario_id):
        usuario = self._obtener(usuario_id)
        if usuario.is_active:
            raise ReglaNegocioError("La cuenta ya está activa")
        return self.repo.cambiar_estado(usuario, True)

    def _obtener(self, usuario_id):
        usuario = self.repo.obtener_por_id(usuario_id)
        if usuario is None:
            raise NoEncontradoError("El usuario no existe")
        return usuario