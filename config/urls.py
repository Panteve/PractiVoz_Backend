from django.urls import include, path

urlpatterns = [
    path("api/usuarios/", include("usuarios.urls")),
    path("api/empresas/", include("empresas.urls")),
    path("api/practicas/", include("practicas.urls")),
]
