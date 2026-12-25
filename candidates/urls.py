from django.urls import path
from . import views
app_name = "candidates"
urlpatterns = [path("dashboard/", views.dashboard, name="dashboard"),
               path("profile/", views.profile_edit, name="profile")]
