from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import APIException

from usuarios.models import Usuario


class CorreoDuplicado(APIException):
    status_code = 409
    default_detail = "Este correo ya está registrado."
    default_code = "email_duplicado"


def normalizar_telefono(value):
    """Acepta formatos comunes y conserva únicamente los 10 dígitos nacionales."""
    value = (value or "").strip()
    if not value:
        return ""
    digits = "".join(character for character in value if character in "0123456789")
    if value.startswith("+57") and digits.startswith("57"):
        digits = digits[2:]
    elif value.startswith("0057") and digits.startswith("0057"):
        digits = digits[4:]
    elif len(digits) == 12 and digits.startswith("57"):
        digits = digits[2:]
    if len(digits) != 10:
        raise serializers.ValidationError("Ingresa un teléfono colombiano de 10 dígitos.")
    return digits


class UsuarioPublicoSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)
    email = serializers.EmailField(source="correo", read_only=True)
    nombre = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()
    activo = serializers.BooleanField(source="is_active", read_only=True)
    tiene_contrasena = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = ("id", "nombres", "apellidos", "nombre", "email", "telefono", "roles", "activo", "tiene_contrasena")

    def get_nombre(self, usuario):
        return " ".join(parte for parte in (usuario.nombres, usuario.apellidos) if parte)

    def get_roles(self, usuario):
        return usuario.roles

    def get_tiene_contrasena(self, usuario):
        return usuario.has_usable_password()


class RegistroSerializer(serializers.Serializer):
    nombres = serializers.CharField(max_length=60, trim_whitespace=True)
    apellidos = serializers.CharField(max_length=60, trim_whitespace=True)
    email = serializers.EmailField(source="correo", max_length=250)
    password = serializers.CharField(source="contrasena", write_only=True, trim_whitespace=False, min_length=15, max_length=128)
    telefono = serializers.CharField(max_length=20, required=True, allow_blank=False, trim_whitespace=True)

    def validate_telefono(self, value):
        return normalizar_telefono(value)

    def validate_nombres(self, value):
        return " ".join(value.split())

    def validate_apellidos(self, value):
        return " ".join(value.split())

    def validate_email(self, value):
        value = value.strip().lower()
        if Usuario.objects.filter(correo__iexact=value).exists():
            raise CorreoDuplicado()
        return value

    def validate_password(self, value):
        usuario = Usuario(
            correo=self.initial_data.get("email", ""),
            nombres=self.initial_data.get("nombres", ""),
            apellidos=self.initial_data.get("apellidos", ""),
        )
        try:
            validate_password(value, user=usuario)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value


class PerfilSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='correo', read_only=True)
    nombre = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()
    activo = serializers.BooleanField(source='is_active', read_only=True)
    tiene_contrasena = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = ('id', 'nombres', 'apellidos', 'nombre', 'email', 'telefono', 'roles', 'activo', 'tiene_contrasena')
        read_only_fields = ('id', 'nombre', 'email', 'roles', 'activo', 'tiene_contrasena')

    def get_nombre(self, usuario):
        return " ".join(parte for parte in (usuario.nombres, usuario.apellidos) if parte)

    def get_roles(self, usuario):
        return usuario.roles

    def get_tiene_contrasena(self, usuario):
        return usuario.has_usable_password()


class PerfilParcialSerializer(serializers.Serializer):
    nombres = serializers.CharField(max_length=60, trim_whitespace=True, required=False)
    apellidos = serializers.CharField(max_length=60, trim_whitespace=True, required=False)
    telefono = serializers.CharField(max_length=20, allow_blank=True, trim_whitespace=True, required=False)

    def validate_nombres(self, value):
        return " ".join(value.split())

    def validate_apellidos(self, value):
        return " ".join(value.split())

    def validate_telefono(self, value):
        return normalizar_telefono(value)


class CambioCorreoSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=250)
    password_actual = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        value = value.strip().lower()
        usuario = self.context['request'].user
        if Usuario.objects.filter(correo__iexact=value).exclude(pk=usuario.pk).exists():
            raise CorreoDuplicado()
        return value


class CambioContrasenaSerializer(serializers.Serializer):
    password_actual = serializers.CharField(write_only=True, trim_whitespace=False)
    password_nueva = serializers.CharField(write_only=True, trim_whitespace=False, min_length=8)

    def validate(self, attrs):
        usuario = self.context['request'].user
        if not usuario.has_usable_password():
            raise serializers.ValidationError({'password_actual': 'Esta cuenta no tiene una contraseña local.'})
        if not usuario.check_password(attrs['password_actual']):
            raise serializers.ValidationError({'password_actual': 'La contraseña actual no es válida.'})
        try:
            validate_password(attrs['password_nueva'], user=usuario)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({'password_nueva': list(exc.messages)}) from exc
        return attrs


class PreferenciasSerializer(serializers.Serializer):
    idioma = serializers.ChoiceField(choices=('es', 'en'), required=False)
    moneda = serializers.ChoiceField(choices=('COP', 'USD'), required=False)
    formato_hora = serializers.ChoiceField(choices=('12', '24'), required=False)
    pantalla_inicio = serializers.ChoiceField(choices=('dashboard', 'pedidos', 'cocina'), required=False)
    alertas_pedidos = serializers.BooleanField(required=False)
    sonido_pedidos = serializers.BooleanField(required=False)
    avisos_cancelacion = serializers.BooleanField(required=False)
    avisos_reservas = serializers.BooleanField(required=False)
    avisos_inventario_bajo = serializers.BooleanField(required=False)
    reporte_semanal = serializers.BooleanField(required=False)

