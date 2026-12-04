from django.urls import path

from autenticacion.views import GoogleLinkView, GoogleLoginView, LoginView, LogoutView, RefreshView

app_name = "autenticacion"

urlpatterns = [
    path("login", LoginView.as_view(), name="login"),
    path("google", GoogleLoginView.as_view(), name="google-login"),
    path("google/vincular", GoogleLinkView.as_view(), name="google-link"),
    path("refresh", RefreshView.as_view(), name="refresh"),
    path("logout", LogoutView.as_view(), name="logout"),
]
