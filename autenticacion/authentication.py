import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from usuarios.models import Usuario


class JWTAutenticacion(BaseAuthentication):
    def authenticate(self, request):
        header = get_authorization_header(request).split()
        if not header:
            return None
        if len(header) != 2 or header[0].lower() != b"bearer":
            raise AuthenticationFailed("Encabezado Authorization inválido.", code="token_invalido")
        try:
            payload = jwt.decode(header[1], settings.SECRET_KEY, algorithms=["HS256"])
            if payload.get("type") != "access":
                raise AuthenticationFailed("Se requiere un token de acceso.", code="token_invalido")
            usuario = Usuario.objects.get(pk=payload["sub"], is_active=True)
        except (jwt.PyJWTError, KeyError, Usuario.DoesNotExist, ValueError) as exc:
            raise AuthenticationFailed("Token inválido o expirado.", code="token_invalido") from exc
        return usuario, payload

    def authenticate_header(self, request):
        return "Bearer"
