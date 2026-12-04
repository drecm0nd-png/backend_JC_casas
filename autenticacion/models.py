from django.conf import settings
from django.db import models


class SesionRefresh(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sesiones_refresh")
    jti = models.CharField(max_length=36, unique=True)
    vence = models.DateTimeField()
    creada_en = models.DateTimeField(auto_now_add=True)
    revocada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["usuario", "revocada_en"])]

    def __str__(self):
        return f"Sesión {self.jti} de {self.usuario_id}"
