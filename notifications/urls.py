from django.urls import path
from . import views
app_name = "notifications"
urlpatterns = [
    path("", views.list_view, name="list"),
    path("count/", views.count, name="count"),
    path("read-all/", views.mark_all, name="mark_all"),
    path("<str:pk>/read/", views.mark_read, name="read"),
]
