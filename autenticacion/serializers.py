from rest_framework import serializers


class CredencialesSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class TokenRefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class CredencialGoogleSerializer(serializers.Serializer):
    credential = serializers.CharField(write_only=True, trim_whitespace=True)
