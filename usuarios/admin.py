from django.contrib import admin

from usuarios.models import Administrador, Cliente, Usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    list_display = ('correo', 'nombre', 'telefono', 'is_active', 'is_staff')
    list_filter = ('is_active', 'is_staff')
    search_fields = ('correo', 'nombre', 'telefono')


admin.site.register((Cliente, Administrador))
