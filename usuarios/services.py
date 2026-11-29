from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction

from usuarios.models import Usuario


@transaction.atomic
def registrar_usuario(*, nombre, email, password, telefono, direccion):
    usuario = Usuario.objects.create_user(
        email=email,
        password=password,
        nombre=nombre,
        telefono=telefono,
        direccion=direccion,
    )
    cliente, _ = Group.objects.get_or_create(name="cliente")
    usuario.roles.add(cliente)
    return usuario


def obtener_usuario_por_email(email):
    return Usuario.objects.filter(email=email.strip().lower()).first()


def asignar_rol_administrador(*, email):
    usuario = obtener_usuario_por_email(email)
    if usuario is None:
        return None
    administrador, _ = Group.objects.get_or_create(name="administrador")
    usuario.roles.add(administrador)
    return usuario
