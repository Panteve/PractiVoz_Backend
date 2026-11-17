from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("registro/", views.RegistroView.as_view()),
    path("login/", views.LoginView.as_view()),
    path("login/refresh/", TokenRefreshView.as_view()),
    path("logout/", views.LogoutView.as_view()),
    path("yo/", views.MiPerfilView.as_view()),
    path("", views.UsuarioListView.as_view()),
    path("<int:usuario_id>/suspender/", views.UsuarioSuspenderView.as_view()),
    path("<int:usuario_id>/reactivar/", views.UsuarioReactivarView.as_view()),
]