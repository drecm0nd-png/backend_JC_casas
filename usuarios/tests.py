from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from rest_framework.test import APIClient

from usuarios.models import Usuario


class RegistroTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.datos = {
            "nombre": "Ana Pérez",
            "email": "ANA@example.com",
            "password": "ClaveSegura_2026!",
            "telefono": "3001234567",
            "direccion": "Calle 1 #2-3",
        }

    def test_registro_crea_cliente_sin_exponer_password(self):
        response = self.client.post("/api/v1/usuarios/registro", self.datos, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["email"], "ana@example.com")
        self.assertNotIn("password", response.data)
        usuario = Usuario.objects.get(email="ana@example.com")
        self.assertTrue(usuario.check_password(self.datos["password"]))
        self.assertEqual(list(usuario.roles.values_list("name", flat=True)), ["cliente"])

    def test_correo_duplicado_responde_409(self):
        self.client.post("/api/v1/usuarios/registro", self.datos, format="json")
        response = self.client.post("/api/v1/usuarios/registro", self.datos, format="json")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["error"]["code"], "email_duplicado")

    def test_registro_no_acepta_rol_privilegiado(self):
        response = self.client.post(
            "/api/v1/usuarios/registro",
            {**self.datos, "roles": ["administrador"], "is_superuser": True},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(list(Usuario.objects.get().roles.values_list("name", flat=True)), ["cliente"])


class AsignarAdministradorTests(TestCase):
    def test_comando_asigna_admin_sin_quitar_rol_cliente(self):
        usuario = Usuario.objects.create_user(
            email="admin@example.com", password="ClaveSegura_2026!", nombre="Admin", telefono="300", direccion="Soacha"
        )
        usuario.roles.add(Group.objects.create(name="cliente"))

        call_command("asignar_administrador", "admin@example.com")

        self.assertEqual(set(usuario.roles.values_list("name", flat=True)), {"cliente", "administrador"})

    def test_comando_falla_si_cuenta_no_existe(self):
        with self.assertRaises(CommandError):
            call_command("asignar_administrador", "no-existe@example.com")
