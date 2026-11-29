from django.urls import path

from usuarios.views import RegistroView

app_name = "usuarios"

urlpatterns = [
    path("registro", RegistroView.as_view(), name="registro"),
]
