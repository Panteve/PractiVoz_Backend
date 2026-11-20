from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("registro/", views.RegistroView.as_view(), name="usuarios-registro-create"),
    path("login/", views.LoginView.as_view(), name="usuarios-login"),
    path("login/refresh/", TokenRefreshView.as_view(), name="usuarios-login-refresh"),
    path("logout/", views.LogoutView.as_view(), name="usuarios-logout"),
    path("yo/", views.MiPerfilView.as_view(), name="usuarios-yo-getOne-update"),
    path("", views.UsuarioListView.as_view(), name="usuarios-getAll"),
    path("<int:usuario_id>/suspender/", views.UsuarioSuspenderView.as_view(), name="usuarios-suspender"),
    path("<int:usuario_id>/reactivar/", views.UsuarioReactivarView.as_view(), name="usuarios-reactivar"),
]