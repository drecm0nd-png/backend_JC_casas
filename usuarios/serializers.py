from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import APIException

from usuarios.models import Usuario


class CorreoDuplicado(APIException):
    status_code = 409
    default_detail = "Este correo ya está registrado."
    default_code = "email_duplicado"


class UsuarioPublicoSerializer(serializers.ModelSerializer):
    roles = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")
    activo = serializers.BooleanField(source="is_active", read_only=True)

    class Meta:
        model = Usuario
        fields = ("id", "nombre", "email", "telefono", "direccion", "roles", "activo", "fecha_registro")


class RegistroSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)
    telefono = serializers.CharField(max_length=30, trim_whitespace=True)
    direccion = serializers.CharField(max_length=255, trim_whitespace=True)

    def validate_email(self, value):
        value = value.strip().lower()
        if Usuario.objects.filter(email__iexact=value).exists():
            raise CorreoDuplicado()
        return value

    def validate_password(self, value):
        usuario = Usuario(
            email=self.initial_data.get("email", ""),
            nombre=self.initial_data.get("nombre", ""),
        )
        try:
            validate_password(value, user=usuario)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value
