from django.urls import path
from . import views
app_name = "recruiters"
urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("candidates/", views.candidate_search, name="candidates"),
    path("candidates/<str:pk>/", views.candidate_detail, name="candidate_detail"),
]
