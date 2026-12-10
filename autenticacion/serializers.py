from rest_framework import serializers


class CredencialesSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=250)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)


class TokenRefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()
