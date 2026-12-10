from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models


class UsuarioManager(BaseUserManager):
    """Gestor del modelo Usuario. El login es el correo, no un username."""

    def create_user(self, correo, contrasena=None, **extra_fields):
        if not correo:
            raise ValueError('El correo es obligatorio')
        correo = self.normalize_email(correo).lower()
        usuario = self.model(correo=correo, **extra_fields)
        usuario.set_password(contrasena)  # guarda hash, nunca texto plano
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, correo, contrasena=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        if extra_fields.get('is_staff') is not True or extra_fields.get('is_superuser') is not True:
            raise ValueError('El superusuario debe tener is_staff e is_superuser activos.')
        return self.create_user(correo, contrasena, **extra_fields)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """
    Tabla Usuario del modelo físico, con clave entera generada por Django.
    """
    correo = models.EmailField(max_length=250, unique=True)
    # AbstractBaseUser ya define 'password'. Lo renombramos a 'contrasena'
    # con db_column para que la columna coincida con el script SQL.
    password = models.CharField('contraseña', max_length=255, db_column='contrasena')
    nombres = models.CharField(max_length=60, blank=True, null=True)
    apellidos = models.CharField(max_length=60, blank=True, null=True)
    telefono = models.CharField(max_length=10, blank=True, null=True)
    imagen = models.CharField(max_length=255, blank=True, null=True)

    # Requeridos por el sistema de permisos de Django (no están en el diagrama)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UsuarioManager()

    USERNAME_FIELD = 'correo'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'usuario'
        verbose_name = 'usuario'
        verbose_name_plural = 'usuarios'

    def __str__(self):
        return self.correo

    @property
    def email(self):
        return self.correo

    @property
    def first_name(self):
        return self.nombres or ''

    @property
    def last_name(self):
        return self.apellidos or ''

    @property
    def roles(self):
        roles = []
        if Cliente.objects.filter(usuario=self).exists():
            roles.append('cliente')
        if Administrador.objects.filter(usuario=self).exists():
            roles.append('administrador')
        return roles


class Cliente(models.Model):
    """Especialización: un Usuario puede ser cliente. PK = FK a Usuario."""
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.PROTECT,
        primary_key=True,
        db_column='id_usuario',
        related_name='cliente',
    )

    class Meta:
        db_table = 'cliente'

    def __str__(self):
        return f'Cliente {self.usuario_id}'


class Administrador(models.Model):
    """Especialización: un Usuario puede ser administrador. PK = FK a Usuario."""
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.PROTECT,
        primary_key=True,
        db_column='id_usuario',
        related_name='administrador',
    )

    class Meta:
        db_table = 'administrador'

    def __str__(self):
        return f'Administrador {self.usuario_id}'


class PreferenciasUsuario(models.Model):
    """Preferencias de visualización y avisos de una cuenta."""
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='preferencias',
    )
    idioma = models.CharField(max_length=5, default='es')
    moneda = models.CharField(max_length=3, default='COP')
    formato_hora = models.CharField(max_length=2, default='12')
    pantalla_inicio = models.CharField(max_length=20, default='dashboard')
    alertas_pedidos = models.BooleanField(default=True)
    sonido_pedidos = models.BooleanField(default=True)
    avisos_cancelacion = models.BooleanField(default=True)
    avisos_reservas = models.BooleanField(default=True)
    avisos_inventario_bajo = models.BooleanField(default=True)
    reporte_semanal = models.BooleanField(default=False)

    class Meta:
        db_table = 'preferencias_usuario'

    def __str__(self):
        return f'Preferencias de {self.usuario_id}'
