from django.urls import path
from . import views
app_name = "applications"
urlpatterns = [
    path("mine/", views.mine, name="mine"),
    path("manage/", views.recruiter_list, name="manage"),
    path("apply/<str:job_id>/", views.apply, name="apply"),
    path("<str:pk>/", views.detail, name="detail"),
    path("<str:pk>/withdraw/", views.withdraw, name="withdraw"),
    path("<str:pk>/status/", views.update_status, name="status"),
    path("<str:pk>/notes/", views.save_notes, name="notes"),
]
