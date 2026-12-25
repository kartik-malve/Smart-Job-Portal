from django.urls import path
from . import views

app_name = "accounts"
urlpatterns = [
    path("register/", views.register, name="register"),
    path("register/<str:role>/", views.register, name="register_role"),
    path("login/", views.login_view, name="login"),
    path("admin-login/", views.admin_login, name="admin_login"),
    path("logout/", views.logout_view, name="logout"),
    path("verify/<str:token>/", views.verify_email, name="verify"),
    path("forgot/", views.forgot_password, name="forgot"),
    path("reset/<str:token>/", views.reset_password, name="reset"),
]
