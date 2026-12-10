from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from autenticacion.serializers import CredencialesSerializer, TokenRefreshSerializer
from autenticacion.services import (
    cerrar_sesion,
    iniciar_sesion,
    renovar_sesion,
)
from usuarios.serializers import UsuarioPublicoSerializer


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    def post(self, request):
        serializer = CredencialesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario, tokens = iniciar_sesion(**serializer.validated_data)
        return Response({"usuario": UsuarioPublicoSerializer(usuario).data, **tokens})


class RefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = renovar_sesion(token=serializer.validated_data["refresh"])
        return Response(tokens)


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cerrar_sesion(token=serializer.validated_data["refresh"])
        return Response(status=status.HTTP_204_NO_CONTENT)
