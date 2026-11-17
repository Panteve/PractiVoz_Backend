from rest_framework.permissions import BasePermission

from .models import Rol


class EsAdmin(BasePermission):
    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.rol == Rol.ADMIN)


class EsEstudiante(BasePermission):
    def has_permission(self, request, view):
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and usuario.rol == Rol.ESTUDIANTE)