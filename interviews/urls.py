from django.urls import path
from . import views
app_name = "interviews"
urlpatterns = [
    path("mine/", views.mine, name="mine"),
    path("manage/", views.manage, name="manage"),
    path("schedule/<str:app_id>/", views.schedule, name="schedule"),
    path("<str:pk>/edit/", views.edit, name="edit"),
]
