import re

from django.db import migrations, models


def normalizar_y_validar_cuentas(apps, schema_editor):
    Usuario = apps.get_model("usuarios", "Usuario")
    db_alias = schema_editor.connection.alias
    errores_telefono = []
    cuentas_google = []

    for usuario in Usuario.objects.using(db_alias).all().only("pk", "telefono", "google_sub").iterator():
        if usuario.google_sub:
            cuentas_google.append(usuario.pk)

        telefono = (usuario.telefono or "").strip()
        if not telefono:
            continue

        digitos = re.sub(r"\D", "", telefono)
        if telefono.startswith("+57") and digitos.startswith("57"):
            digitos = digitos[2:]
        elif telefono.startswith("0057") and digitos.startswith("0057"):
            digitos = digitos[4:]
        elif len(digitos) == 12 and digitos.startswith("57"):
            digitos = digitos[2:]

        if len(digitos) != 10:
            errores_telefono.append(usuario.pk)
        else:
            Usuario.objects.using(db_alias).filter(pk=usuario.pk).update(telefono=digitos)

    mensajes = []
    if errores_telefono:
        mensajes.append(
            "Teléfonos que no se pueden normalizar a 10 dígitos; IDs de usuario: "
            + ", ".join(map(str, errores_telefono))
        )
    if cuentas_google:
        mensajes.append(
            "Hay cuentas vinculadas a Google antes de eliminar esa identidad; IDs de usuario: "
            + ", ".join(map(str, cuentas_google))
        )
    if mensajes:
        raise RuntimeError("No se aplicó la migración. " + " ".join(mensajes))


class Migration(migrations.Migration):
    dependencies = [("usuarios", "0007_preferencias_usuario")]

    operations = [
        migrations.RunPython(normalizar_y_validar_cuentas, migrations.RunPython.noop),
        migrations.RemoveField(model_name="usuario", name="google_sub"),
        migrations.AlterField(
            model_name="usuario",
            name="telefono",
            field=models.CharField(blank=True, max_length=10, null=True),
        ),
    ]
