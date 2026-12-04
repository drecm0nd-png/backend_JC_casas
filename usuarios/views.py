from django.db import IntegrityError
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from usuarios.models import Usuario
from usuarios.serializers import RegistroSerializer, UsuarioPublicoSerializer
from usuarios.services import registrar_usuario


class RegistroView(APIView):
    permission_classes = [AllowAny]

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
