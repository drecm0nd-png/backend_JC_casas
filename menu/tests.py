from django.test import TestCase
from usuarios.models import Administrador, Usuario
from menu.models import Categoria, Ingrediente, Menu, MenuCategoria, MenuDetalle
from menu.services import ErrorReglaMenu, validar_ingredientes_menu


class ReglasMenuTests(TestCase):
    def setUp(self):
        admin_user = Usuario.objects.create_user(correo='admin@example.com', contrasena='ClaveSegura_2026!')
        self.admin = Administrador.objects.create(usuario=admin_user)
        self.categorias = [Categoria.objects.create(nombre=n) for n in ('base A', 'base B', 'base C')]
        self.menu = Menu.objects.create(fecha='2026-12-03', administrador=self.admin)
        self.ingredientes = []
        for index, categoria in enumerate(self.categorias):
            MenuCategoria.objects.create(menu=self.menu, categoria=categoria)
            ingrediente = Ingrediente.objects.create(
                codigo=f'T{index}', categoria=categoria, nombre=f'Ingrediente {index}', cantidad=10,
            )
            self.ingredientes.append(ingrediente)
            MenuDetalle.objects.create(menu=self.menu, categoria=categoria, ingrediente=ingrediente)

    def test_valida_una_opcion_por_categoria_del_menu(self):
        detalles = validar_ingredientes_menu(menu=self.menu, codigos=[i.codigo for i in self.ingredientes])
        self.assertEqual(len(detalles), 3)

    def test_rechaza_ingrediente_que_no_ofrece_el_menu(self):
        with self.assertRaises(ErrorReglaMenu):
            validar_ingredientes_menu(menu=self.menu, codigos=['NOPE', self.ingredientes[1].codigo, self.ingredientes[2].codigo])
