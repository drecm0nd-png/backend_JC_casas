from django.core.management.base import BaseCommand, CommandError

from usuarios.services import asignar_rol_administrador


class Command(BaseCommand):
    help = "Asigna el rol administrador a una cuenta existente identificada por correo."

    def add_arguments(self, parser):
        parser.add_argument("email", help="Correo de la cuenta que recibirá el rol administrador.")

    def handle(self, *args, **options):
        usuario = asignar_rol_administrador(email=options["email"])
        if usuario is None:
            raise CommandError("No existe una cuenta con ese correo.")
        self.stdout.write(self.style.SUCCESS(f"Rol administrador asignado a {usuario.email}."))
