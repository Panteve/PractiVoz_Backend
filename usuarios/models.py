from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower

from .validators import validar_alias


class Rol(models.TextChoices):
    ESTUDIANTE = "estudiante", "Estudiante"
    ADMIN = "admin", "Administrador"

#Esto esta para que tome el correo como unico y no el username, ademas de que se pueda loguear con el correo y no con el username.
class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _crear(self, email, password, **extra):
        if not email:
            raise ValueError("El correo es obligatorio")
        usuario = self.model(email=self.normalize_email(email).lower(), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra):
        extra.setdefault("rol", Rol.ESTUDIANTE)
        return self._crear(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("rol", Rol.ADMIN)
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self._crear(email, password, **extra)


class Usuario(AbstractUser):
    username = None
    first_name = None
    last_name = None
    last_login = None

    email = models.EmailField(unique=True)
    alias = models.CharField(max_length=20, validators=[validar_alias])
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.ESTUDIANTE)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["alias"]

    objects = UsuarioManager()

    class Meta:
        constraints = [
            # Alias único sin importar mayúsculas (Ana_01 == ana_01)
            models.UniqueConstraint(Lower("alias"), name="usuario_alias_unico_ci"),
        ]

    @property
    def estado(self):
        return "activo" if self.is_active else "suspendido"