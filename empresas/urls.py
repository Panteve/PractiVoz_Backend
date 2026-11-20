from django.urls import path

from . import views

urlpatterns = [
    path("", views.EmpresaListView.as_view(), name="empresas-getAll"),
    path("ranking/", views.EmpresaRankingView.as_view(), name="empresas-ranking-getAll"),
    path("<int:empresa_id>/", views.EmpresaDetailView.as_view(), name="empresas-getOne-update"),
    path("<int:empresa_id>/aprobar/", views.EmpresaAprobarView.as_view(), name="empresas-aprobar"),
    path("<int:empresa_id>/rechazar/", views.EmpresaRechazarView.as_view(), name="empresas-rechazar"),
    path("<int:empresa_id>/redirigir/", views.EmpresaRedirigirView.as_view(), name="empresas-redirigir"),
    path("<int:empresa_id>/ocultar/", views.EmpresaOcultarView.as_view(), name="empresas-ocultar"),
    path("<int:empresa_id>/mostrar/", views.EmpresaMostrarView.as_view(), name="empresas-mostrar"),
]
