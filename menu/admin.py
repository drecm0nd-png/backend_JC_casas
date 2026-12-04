from django.contrib import admin
from menu.models import Adicional, Categoria, Configuracion, Ingrediente, Menu, MenuCategoria, MenuDetalle

admin.site.register((Adicional, Categoria, Configuracion, Ingrediente, Menu, MenuCategoria, MenuDetalle))
