from django.db import IntegrityError
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from usuarios.models import Usuario
from usuarios.serializers import (
    CambioContrasenaSerializer,
    CambioCorreoSerializer,
    PerfilParcialSerializer,
    PerfilSerializer,
    PreferenciasSerializer,
    RegistroSerializer,
    UsuarioPublicoSerializer,
)
from usuarios.services import (
    actualizar_perfil,
    actualizar_preferencias,
    cambiar_contrasena,
    cambiar_correo,
    obtener_o_crear_preferencias,
    registrar_usuario,
)


class RegistroView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_register"

    def post(self, request):
        serializer = RegistroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            usuario = registrar_usuario(**serializer.validated_data)
        except IntegrityError as exc:
            # Cubre la carrera entre la validación de correo y la restricción única.
            from usuarios.serializers import CorreoDuplicado

            if not Usuario.objects.filter(correo=serializer.validated_data["correo"]).exists():
                raise
            raise CorreoDuplicado() from exc
        return Response(UsuarioPublicoSerializer(usuario).data, status=status.HTTP_201_CREATED)


class PerfilView(APIView):
    def get(self, request):
        return Response(PerfilSerializer(request.user).data)

    def patch(self, request):
        serializer = PerfilParcialSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        usuario = actualizar_perfil(usuario=request.user, cambios=serializer.validated_data)
        return Response(PerfilSerializer(usuario).data)


class CambioCorreoView(APIView):
    def patch(self, request):
        serializer = CambioCorreoSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        try:
            usuario = cambiar_correo(usuario=request.user, **serializer.validated_data)
        except IntegrityError as exc:
            from usuarios.serializers import CorreoDuplicado

            if not Usuario.objects.filter(correo__iexact=serializer.validated_data['email']).exclude(pk=request.user.pk).exists():
                raise
            raise CorreoDuplicado() from exc
        return Response(PerfilSerializer(usuario).data)


class CambioContrasenaView(APIView):
    def post(self, request):
        serializer = CambioContrasenaSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        cambiar_contrasena(usuario=request.user, password_nueva=serializer.validated_data['password_nueva'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class PreferenciasView(APIView):
    def get(self, request):
        preferencias = obtener_o_crear_preferencias(usuario=request.user)
        return Response(PreferenciasSerializer(preferencias).data)

    def patch(self, request):
        serializer = PreferenciasSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        preferencias = actualizar_preferencias(usuario=request.user, cambios=serializer.validated_data)
        return Response(PreferenciasSerializer(preferencias).data)
