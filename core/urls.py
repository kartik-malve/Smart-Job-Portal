from django.urls import path
from . import views

app_name = "core"
urlpatterns = [
    path("", views.landing, name="landing"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("dashboard/", views.dashboard_redirect, name="dashboard"),
    path("media/<path:path>", views.public_media, name="media"),
]
