from django.contrib.auth import views as auth_views
from django.urls import path
from .views import RegisterView, ProfileDetailView, ProfileUpdateView

app_name = "accounts"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/<int:pk>/", ProfileDetailView.as_view(), name="profile"),
    path("profile/<int:pk>/edit/", ProfileUpdateView.as_view(), name="profile_edit"),
]
