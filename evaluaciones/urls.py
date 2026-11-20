from django.urls import path

from . import views

urlpatterns = [
    path("", views.EvaluacionListCreateView.as_view(), name="evaluaciones-getAll-create"),
    path("<int:evaluacion_id>/", views.EvaluacionDetailView.as_view(), name="evaluaciones-getOne-update"),
    path("<int:evaluacion_id>/retirar/", views.EvaluacionRetirarView.as_view(), name="evaluaciones-retirar"),
    path("<int:evaluacion_id>/publicar/", views.EvaluacionPublicarView.as_view(), name="evaluaciones-publicar"),
    path("<int:evaluacion_id>/ocultar/", views.EvaluacionOcultarView.as_view(), name="evaluaciones-ocultar"),
    path("<int:evaluacion_id>/comentario/retirar/", views.ComentarioRetirarView.as_view(), name="evaluaciones-comentario-retirar"),
    path("<int:evaluacion_id>/comentario/aprobar/", views.ComentarioAprobarView.as_view(), name="evaluaciones-comentario-aprobar"),
    path("<int:evaluacion_id>/comentario/rechazar/", views.ComentarioRechazarView.as_view(), name="evaluaciones-comentario-rechazar"),
    path("<int:evaluacion_id>/comentario/ocultar/", views.ComentarioOcultarView.as_view(), name="evaluaciones-comentario-ocultar"),
    path("comentarios/", views.ComentarioModeracionView.as_view(), name="evaluaciones-comentarios-getAll"),
    path("criterios/", views.CriterioListCreateView.as_view(), name="criterios-getAll-create"),
    path("criterios/<int:criterio_id>/", views.CriterioDetailView.as_view(), name="criterios-update"),
]
