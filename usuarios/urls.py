from django.urls import path

from usuarios.views import (
    CambioContrasenaView,
    CambioCorreoView,
    PerfilView,
    PreferenciasView,
    RegistroView,
)

app_name = "usuarios"

urlpatterns = [
    path("registro", RegistroView.as_view(), name="registro"),
    path('me', PerfilView.as_view(), name='perfil'),
    path('me/email', CambioCorreoView.as_view(), name='cambio-correo'),
    path('me/password', CambioContrasenaView.as_view(), name='cambio-contrasena'),
    path('me/preferencias', PreferenciasView.as_view(), name='preferencias'),
]
