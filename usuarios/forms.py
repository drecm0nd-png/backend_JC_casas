from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from usuarios.models import Usuario


class CrearUsuarioAdminForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ("email", "nombre", "telefono", "direccion")


class EditarUsuarioAdminForm(UserChangeForm):
    class Meta:
        model = Usuario
        fields = "__all__"
