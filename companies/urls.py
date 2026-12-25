from django.urls import path
from . import views
app_name = "companies"
urlpatterns = [path("edit/", views.company_edit, name="edit")]
