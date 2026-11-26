from django.urls import path

from . import views

urlpatterns = [
    path("consultas-autor/", views.ConsultaAutorListCreateView.as_view(), name="auditoria-consultas-getAll-create"),
    path("consultas-autor/<int:consulta_id>/", views.ConsultaAutorDetailView.as_view(), name="auditoria-consultas-getOne"),
]
