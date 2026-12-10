from datetime import timedelta
from uuid import uuid4

import jwt  # PyJWT se instala con ese nombre, aunque el módulo importable es jwt.
from django.conf import settings
from django.contrib.auth import authenticate
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from autenticacion.models import SesionRefresh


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
