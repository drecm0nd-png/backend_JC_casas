from django.test import TestCase
from menu.models import Adicional, Categoria, Configuracion, Ingrediente, Menu, MenuCategoria, MenuDetalle
from pedido.models import Comanda, Estado, MetodoPago, PedidoEstado
from pedido.services import ErrorReglaPedido, cambiar_estado, confirmar_pedido, crear_pedido, estado_actual
from usuarios.models import Administrador, Cliente, Usuario


class ReglasPedidoTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(correo='cliente@example.com', contrasena='ClaveSegura_2026!')
        self.cliente = Cliente.objects.create(usuario=self.usuario)
        admin_user = Usuario.objects.create_user(correo='admin@example.com', contrasena='ClaveSegura_2026!')
        self.admin = Administrador.objects.create(usuario=admin_user)
        self.menu = Menu.objects.create(fecha='2026-12-03', administrador=self.admin)
        self.codigos = []
        for index, nombre in enumerate(('test principio', 'test acompañamiento', 'test proteína')):
            categoria = Categoria.objects.create(nombre=nombre)
            MenuCategoria.objects.create(menu=self.menu, categoria=categoria)
            ingrediente = Ingrediente.objects.create(
                codigo=f'P{index}', categoria=categoria, nombre=nombre, cantidad=10,
            )
            self.codigos.append(ingrediente.codigo)
            MenuDetalle.objects.create(menu=self.menu, categoria=categoria, ingrediente=ingrediente)
        Configuracion.objects.update_or_create(clave='precio_almuerzo', defaults={'valor': 12000})
        Configuracion.objects.update_or_create(clave='costo_envio', defaults={'valor': 1500})
        self.adicional = Adicional.objects.create(nombre='extra test', descripcion='prueba', precio=2000)
        self.metodo = MetodoPago.objects.get(nombre='nequi')

    def _nuevo_pedido(self, cantidad=2):
        lineas = [
            {'menu': self.menu, 'ingredientes': self.codigos,
             'adicionales': [self.adicional.pk] if index == 0 else []}
            for index in range(cantidad)
        ]
        return crear_pedido(
            cliente=self.cliente, direccion='Calle de prueba', metodo_pago=self.metodo, almuerzos=lineas,
        )

    def test_confirmar_congela_total_descuenta_stock_y_crea_comanda(self):
        pedido = self._nuevo_pedido()
        confirmar_pedido(pedido_id=pedido.pk)
        pedido.refresh_from_db()
        self.assertEqual(pedido.precio_total, 27500)
        self.assertEqual(Comanda.objects.filter(pedido=pedido).count(), 1)
        self.assertEqual(estado_actual(pedido), 'confirmado')
        self.assertEqual(list(Ingrediente.objects.order_by('codigo').values_list('cantidad', flat=True)), [8, 8, 8])

    def test_stock_insuficiente_revierte_toda_la_confirmacion(self):
        Ingrediente.objects.filter(codigo=self.codigos[1]).update(cantidad=0)
        pedido = self._nuevo_pedido()
        with self.assertRaises(ValueError):
            confirmar_pedido(pedido_id=pedido.pk)
        pedido.refresh_from_db()
        self.assertEqual(estado_actual(pedido), 'pendiente')
        self.assertFalse(Comanda.objects.filter(pedido=pedido).exists())
        self.assertEqual(Ingrediente.objects.get(codigo=self.codigos[0]).cantidad, 10)

    def test_cancelacion_no_se_permite_despues_de_enviar(self):
        pedido = self._nuevo_pedido(cantidad=1)
        confirmar_pedido(pedido_id=pedido.pk)
        cambiar_estado(pedido_id=pedido.pk, nuevo_estado='enviado')
        with self.assertRaises(ErrorReglaPedido):
            cambiar_estado(pedido_id=pedido.pk, nuevo_estado='cancelado')

    def test_pedido_pendiente_puede_cancelarse_y_el_cancelado_es_terminal(self):
        pedido = self._nuevo_pedido(cantidad=1)
        cambiar_estado(pedido_id=pedido.pk, nuevo_estado='cancelado')
        self.assertEqual(estado_actual(pedido), 'cancelado')
        with self.assertRaises(ErrorReglaPedido):
            cambiar_estado(pedido_id=pedido.pk, nuevo_estado='pendiente')

    def test_pedido_confirmado_puede_cancelarse(self):
        pedido = self._nuevo_pedido(cantidad=1)
        confirmar_pedido(pedido_id=pedido.pk)
        cambiar_estado(pedido_id=pedido.pk, nuevo_estado='cancelado')
        self.assertEqual(estado_actual(pedido), 'cancelado')
