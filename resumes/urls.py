from django.urls import path
from . import views
app_name = "resumes"
urlpatterns = [
    path("", views.resume_list, name="list"),
    path("analysis/", views.analysis, name="analysis"),
    path("<str:pk>/review/", views.review, name="review"),
    path("<str:pk>/delete/", views.delete, name="delete"),
    path("<str:pk>/download/", views.download, name="download"),
]
