from datetime import timedelta
from uuid import uuid4

import jwt  # PyJWT se instala con ese nombre, aunque el módulo importable es jwt.
from django.conf import settings
from django.contrib.auth import authenticate
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, AuthenticationFailed

from autenticacion.models import SesionRefresh
from usuarios.services import obtener_o_crear_usuario_google, vincular_google


class GoogleNoDisponible(APIException):
    status_code = 503
    default_detail = "No fue posible validar la credencial de Google en este momento."
    default_code = "google_no_disponible"


def _duraciones():
    access = getattr(settings, "JWT_ACCESS_TTL_SECONDS", None)
    refresh = getattr(settings, "JWT_REFRESH_TTL_SECONDS", None)
    try:
        access, refresh = int(access), int(refresh)
    except (TypeError, ValueError) as exc:
        raise RuntimeError("Las duraciones JWT deben ser enteros positivos.") from exc
    if access <= 0 or refresh <= access:
        raise RuntimeError("La duración refresh debe ser mayor que access y ambas positivas.")
    return access, refresh


def _crear_token(usuario, tipo, segundos):
    ahora = timezone.now()
    jti = str(uuid4())
    payload = {
        "sub": str(usuario.pk),
        "type": tipo,
        "jti": jti,
        "iat": ahora,
        "exp": ahora + timedelta(seconds=segundos),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    return token, jti, payload["exp"]


def _emitir_par(usuario):
    access_ttl, refresh_ttl = _duraciones()
    access, _, _ = _crear_token(usuario, "access", access_ttl)
    refresh, jti, vence = _crear_token(usuario, "refresh", refresh_ttl)
    SesionRefresh.objects.create(usuario=usuario, jti=jti, vence=vence)
    return {"access": access, "refresh": refresh}


def iniciar_sesion(*, email, password):
    usuario = authenticate(correo=email.strip().lower(), password=password)
    if usuario is None or not usuario.is_active:
        raise AuthenticationFailed("Correo o contraseña inválidos.", code="credenciales_invalidas")
    return usuario, _emitir_par(usuario)


def _verificar_credencial_google(credential):
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", None)
    if not client_id:
        raise ImproperlyConfigured("Define GOOGLE_CLIENT_ID para habilitar el acceso con Google.")

    # El transporte HTTP de google-auth usa requests, declarado en requirements.txt.
    from google.auth.exceptions import GoogleAuthError
    from google.auth.transport.requests import Request
    from google.oauth2 import id_token

    try:
        claims = id_token.verify_oauth2_token(credential, Request(), audience=client_id)
    except ValueError as exc:
        raise AuthenticationFailed("La credencial de Google es inválida o expiró.", code="google_token_invalido") from exc
    except GoogleAuthError as exc:
        raise GoogleNoDisponible() from exc

    if claims.get("email_verified") is not True:
        raise AuthenticationFailed("Google debe confirmar que el correo está verificado.", code="correo_google_no_verificado")
    if not claims.get("sub") or not claims.get("email"):
        raise AuthenticationFailed("La credencial no contiene una identidad válida.", code="google_token_invalido")
    return claims


def iniciar_sesion_google(*, credential):
    claims = _verificar_credencial_google(credential)
    usuario = obtener_o_crear_usuario_google(
        sub=claims["sub"],
        correo=claims["email"],
        nombre=claims.get("name") or "",
        imagen=claims.get("picture") or "",
    )
    if not usuario.is_active:
        raise AuthenticationFailed("La cuenta está inactiva.", code="cuenta_inactiva")
    return usuario, _emitir_par(usuario)


def vincular_cuenta_google(*, usuario, credential):
    claims = _verificar_credencial_google(credential)
    return vincular_google(usuario=usuario, sub=claims["sub"])


def _decodificar(token, tipo):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AuthenticationFailed("Token inválido o expirado.", code="token_invalido") from exc
    if payload.get("type") != tipo:
        raise AuthenticationFailed("Tipo de token inválido.", code="token_invalido")
    return payload


@transaction.atomic
def renovar_sesion(*, token):
    payload = _decodificar(token, "refresh")
    try:
        sesion = SesionRefresh.objects.select_for_update().select_related("usuario").get(jti=payload["jti"])
    except (SesionRefresh.DoesNotExist, KeyError) as exc:
        raise AuthenticationFailed("La sesión no está vigente.", code="sesion_revocada") from exc
    if sesion.revocada_en or sesion.vence <= timezone.now() or not sesion.usuario.is_active:
        raise AuthenticationFailed("La sesión no está vigente.", code="sesion_revocada")
    if str(sesion.usuario_id) != payload.get("sub"):
        raise AuthenticationFailed("La sesión no está vigente.", code="sesion_revocada")
    sesion.revocada_en = timezone.now()
    sesion.save(update_fields=["revocada_en"])
    return _emitir_par(sesion.usuario)


def cerrar_sesion(*, token):
    payload = _decodificar(token, "refresh")
    try:
        sesion = SesionRefresh.objects.get(jti=payload["jti"])
    except (SesionRefresh.DoesNotExist, KeyError) as exc:
        raise AuthenticationFailed("La sesión no está vigente.", code="sesion_revocada") from exc
    if sesion.revocada_en:
        raise AuthenticationFailed("La sesión ya fue cerrada.", code="sesion_revocada")
    sesion.revocada_en = timezone.now()
    sesion.save(update_fields=["revocada_en"])
