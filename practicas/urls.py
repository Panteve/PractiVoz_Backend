from django.urls import path

from . import views

urlpatterns = [
    path("", views.PracticaListCreateView.as_view()),
    path("<int:practica_id>/", views.PracticaDetailView.as_view()),
    path("<int:practica_id>/anular/", views.PracticaAnularView.as_view()),
]
