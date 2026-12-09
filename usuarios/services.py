from django.db import IntegrityError, transaction
from rest_framework.exceptions import APIException

from .models import Administrador, Cliente, PreferenciasUsuario, Usuario


class CuentaGoogleConflictiva(APIException):
    status_code = 409
    default_detail = 'La cuenta de Google ya está vinculada o el correo pertenece a una cuenta local.'
    default_code = 'cuenta_google_conflictiva'


@transaction.atomic
def registrar_usuario(*, correo, contrasena, nombre='', telefono='', imagen=''):
    """Crea una cuenta pública y su rol cliente."""
    if Usuario.objects.filter(correo__iexact=correo.strip()).exists():
        raise ValueError('Ya existe un usuario con ese correo')
    usuario = Usuario.objects.create_user(
        correo=correo,
        contrasena=contrasena,
        nombre=nombre,
        telefono=telefono,
        imagen=imagen,
    )
    hacer_cliente(usuario)
    PreferenciasUsuario.objects.get_or_create(usuario=usuario)
    return usuario


@transaction.atomic
def hacer_cliente(usuario):
    """Convierte a un usuario en cliente. Si ya lo es, no hace nada."""
    cliente, _ = Cliente.objects.get_or_create(usuario=usuario)
    return cliente


@transaction.atomic
def hacer_administrador(usuario):
    """Convierte a un usuario en administrador. Si ya lo es, no hace nada."""
    admin, _ = Administrador.objects.get_or_create(usuario=usuario)
    return admin


def es_cliente(usuario):
    return Cliente.objects.filter(usuario=usuario).exists()


def es_administrador(usuario):
    return Administrador.objects.filter(usuario=usuario).exists()


@transaction.atomic
def actualizar_perfil(*, usuario, cambios):
    usuario = Usuario.objects.select_for_update().get(pk=usuario.pk)
    for campo, valor in cambios.items():
        setattr(usuario, campo, valor)
    if cambios:
        usuario.save(update_fields=list(cambios))
    return usuario


@transaction.atomic
def cambiar_correo(*, usuario, email, password_actual):
    usuario = Usuario.objects.select_for_update().get(pk=usuario.pk)
    if not usuario.has_usable_password() or not usuario.check_password(password_actual):
        from rest_framework.exceptions import AuthenticationFailed
        raise AuthenticationFailed('La contraseña actual no es válida.', code='credenciales_invalidas')
    if Usuario.objects.filter(correo__iexact=email).exclude(pk=usuario.pk).exists():
        from usuarios.serializers import CorreoDuplicado
        raise CorreoDuplicado()
    usuario.correo = email
    usuario.save(update_fields=['correo'])
    return usuario


@transaction.atomic
def cambiar_contrasena(*, usuario, password_nueva):
    usuario = Usuario.objects.select_for_update().get(pk=usuario.pk)
    usuario.set_password(password_nueva)
    usuario.save(update_fields=['password'])


@transaction.atomic
def actualizar_preferencias(*, usuario, cambios):
    preferencias, _ = PreferenciasUsuario.objects.select_for_update().get_or_create(usuario=usuario)
    for campo, valor in cambios.items():
        setattr(preferencias, campo, valor)
    if cambios:
        preferencias.save(update_fields=list(cambios))
    return preferencias


def obtener_o_crear_preferencias(*, usuario):
    preferencias, _ = PreferenciasUsuario.objects.get_or_create(usuario=usuario)
    return preferencias


@transaction.atomic
def asignar_rol_administrador(*, email):
    try:
        usuario = Usuario.objects.get(correo__iexact=email.strip())
    except Usuario.DoesNotExist:
        return None
    hacer_administrador(usuario)
    return usuario


def _obtener_o_crear_usuario_google(*, sub, correo, nombre, imagen):
    usuario = Usuario.objects.filter(google_sub=sub).first()
    if usuario is not None:
        return usuario

    correo = correo.strip().lower()
    if Usuario.objects.filter(correo__iexact=correo).exists():
        raise CuentaGoogleConflictiva()
    usuario = Usuario.objects.create_user(
        correo=correo,
        contrasena=None,
        nombre=nombre[:30],
        imagen=imagen[:255],
        google_sub=sub,
    )
    hacer_cliente(usuario)
    return usuario


def obtener_o_crear_usuario_google(*, sub, correo, nombre='', imagen=''):
    try:
        with transaction.atomic():
            return _obtener_o_crear_usuario_google(sub=sub, correo=correo, nombre=nombre, imagen=imagen)
    except IntegrityError as exc:
        # La restricción única evita que accesos simultáneos dupliquen correo o identidad.
        raise CuentaGoogleConflictiva() from exc


@transaction.atomic
def vincular_google(*, usuario, sub):
    usuario = Usuario.objects.select_for_update().get(pk=usuario.pk)
    if usuario.google_sub == sub:
        return usuario
    if usuario.google_sub or Usuario.objects.filter(google_sub=sub).exists():
        raise CuentaGoogleConflictiva()
    usuario.google_sub = sub
    usuario.save(update_fields=['google_sub'])
    return usuario
