from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from usuarios.forms import CrearUsuarioAdminForm, EditarUsuarioAdminForm
from usuarios.models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    model = Usuario
    form = EditarUsuarioAdminForm
    add_form = CrearUsuarioAdminForm
    ordering = ("email",)
    list_display = ("email", "nombre", "is_active", "is_staff")
    search_fields = ("email", "nombre", "telefono")
    filter_horizontal = ("groups", "user_permissions")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Perfil", {"fields": ("nombre", "telefono", "direccion")}),
        ("Permisos", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Fechas", {"fields": ("last_login", "fecha_registro")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "nombre", "telefono", "direccion", "password1", "password2")}),
    )
