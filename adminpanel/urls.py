from django.urls import path
from . import views
app_name = "adminpanel"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("users/", views.users, name="users"),
    path("users/<str:pk>/toggle/", views.toggle_user, name="toggle_user"),
    path("recruiters/<str:pk>/<str:decision>/", views.recruiter_decision, name="recruiter_decision"),
    path("companies/", views.companies, name="companies"),
    path("jobs/", views.jobs, name="jobs"),
    path("jobs/<str:pk>/<str:action>/", views.job_action, name="job_action"),
    path("applications/", views.applications, name="applications"),
    path("reports/", views.reports, name="reports"),
    path("export/<str:kind>.csv", views.export_csv, name="export"),
]
