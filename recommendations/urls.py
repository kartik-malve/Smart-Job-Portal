from django.urls import path
from . import views
app_name = "recommendations"
urlpatterns = [path("", views.recommended, name="recommended"),
               path("job/<str:job_id>/", views.job_match, name="job_match")]
