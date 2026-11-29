from django.test import TestCase, override_settings
from rest_framework.test import APIClient, APIRequestFactory

from autenticacion.authentication import JWTAutenticacion
from usuarios.models import Usuario


@override_settings(JWT_ACCESS_TTL_SECONDS=60, JWT_REFRESH_TTL_SECONDS=3600)
class AutenticacionTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            email="ana@example.com",
            password="ClaveSegura_2026!",
            nombre="Ana Pérez",
            telefono="3001234567",
            direccion="Calle 1 #2-3",
        )
        self.client = APIClient()

    def iniciar(self):
        return self.client.post(
            "/api/v1/autenticacion/login",
            {"email": "ANA@example.com", "password": "ClaveSegura_2026!"},
            format="json",
        )

    def test_login_entrega_tokens_y_perfil_publico(self):
        response = self.iniciar()

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["usuario"]["email"], "ana@example.com")
        self.assertNotIn("password", response.data["usuario"])

    def test_login_rechaza_credenciales_incorrectas_con_formato_de_error(self):
        response = self.client.post(
            "/api/v1/autenticacion/login",
            {"email": "ana@example.com", "password": "incorrecta"},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["error"]["code"], "credenciales_invalidas")

    def test_cuenta_inactiva_no_puede_iniciar_sesion(self):
        self.usuario.is_active = False
        self.usuario.save(update_fields=["is_active"])

        response = self.iniciar()

        self.assertEqual(response.status_code, 401)

    def test_refresh_rota_y_revoca_el_token_anterior(self):
        par_inicial = self.iniciar().data
        response = self.client.post(
            "/api/v1/autenticacion/refresh", {"refresh": par_inicial["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.data["refresh"], par_inicial["refresh"])
        repetido = self.client.post(
            "/api/v1/autenticacion/refresh", {"refresh": par_inicial["refresh"]}, format="json"
        )
        self.assertEqual(repetido.status_code, 401)

    def test_logout_revoca_refresh(self):
        tokens = self.iniciar().data
        response = self.client.post(
            "/api/v1/autenticacion/logout", {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, 204)
        refresh = self.client.post(
            "/api/v1/autenticacion/refresh", {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(refresh.status_code, 401)

    def test_token_access_autentica_ruta_protegida(self):
        tokens = self.iniciar().data
        request = APIRequestFactory().get("/api/v1/recurso", HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

        autenticado, payload = JWTAutenticacion().authenticate(request)

        self.assertEqual(autenticado, self.usuario)
        self.assertEqual(payload["type"], "access")
