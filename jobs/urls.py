from django.urls import path
from . import views
app_name = "jobs"
urlpatterns = [
    path("", views.job_list, name="list"),
    path("saved/", views.saved_list, name="saved"),
    path("manage/", views.manage, name="manage"),
    path("new/", views.job_create, name="create"),
    path("<str:pk>/", views.job_detail, name="detail"),
    path("<str:pk>/edit/", views.job_edit, name="edit"),
    path("<str:pk>/delete/", views.job_delete, name="delete"),
    path("<str:pk>/save/", views.toggle_save, name="toggle_save"),
]
