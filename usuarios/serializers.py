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
    id = serializers.IntegerField(source="pk", read_only=True)
    email = serializers.EmailField(source="correo", read_only=True)
    roles = serializers.SerializerMethodField()
    activo = serializers.BooleanField(source="is_active", read_only=True)

    class Meta:
        model = Usuario
        fields = ("id", "nombre", "email", "telefono", "roles", "activo")

    def get_roles(self, usuario):
        return usuario.roles


class RegistroSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=30, trim_whitespace=True)
    email = serializers.EmailField(source="correo", max_length=250)
    password = serializers.CharField(source="contrasena", write_only=True, trim_whitespace=False, min_length=8)
    telefono = serializers.CharField(max_length=14, required=False, allow_blank=True, trim_whitespace=True)

    def validate_email(self, value):
        value = value.strip().lower()
        if Usuario.objects.filter(correo__iexact=value).exists():
            raise CorreoDuplicado()
        return value

    def validate_password(self, value):
        usuario = Usuario(
            correo=self.initial_data.get("email", ""),
            nombre=self.initial_data.get("nombre", ""),
        )
        try:
            validate_password(value, user=usuario)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value
