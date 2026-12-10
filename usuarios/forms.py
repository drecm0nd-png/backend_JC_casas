from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from usuarios.models import Usuario


class CrearUsuarioAdminForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ("correo", "nombres", "apellidos", "telefono")


class EditarUsuarioAdminForm(UserChangeForm):
    class Meta:
        model = Usuario
        fields = "__all__"
