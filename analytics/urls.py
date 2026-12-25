from django.urls import path
from . import views
app_name = "analytics"
urlpatterns = [
    path("recruiter/", views.recruiter_page, name="recruiter"),
    path("api/recruiter/", views.recruiter_api, name="recruiter_api"),
    path("api/admin/", views.admin_api, name="admin_api"),
]
