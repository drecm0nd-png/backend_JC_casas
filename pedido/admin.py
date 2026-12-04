from django.contrib import admin
from pedido.models import Almuerzo, AlmuerzoAdicional, AlmuerzoDetalle, Comanda, Estado, MetodoPago, Pedido, PedidoEstado

admin.site.register((Almuerzo, AlmuerzoAdicional, AlmuerzoDetalle, Comanda, Estado, MetodoPago, Pedido, PedidoEstado))
