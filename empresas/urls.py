from django.urls import path

from . import views

urlpatterns = [
    path("", views.EmpresaListCreateView.as_view()),
    path("<int:empresa_id>/", views.EmpresaDetailView.as_view()),
    path("<int:empresa_id>/aprobar/", views.EmpresaAprobarView.as_view()),
    path("<int:empresa_id>/rechazar/", views.EmpresaRechazarView.as_view()),
    path("<int:empresa_id>/redirigir/", views.EmpresaRedirigirView.as_view()),
    path("<int:empresa_id>/ocultar/", views.EmpresaOcultarView.as_view()),
    path("<int:empresa_id>/mostrar/", views.EmpresaMostrarView.as_view()),
]
