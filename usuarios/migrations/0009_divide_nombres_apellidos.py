from django.db import migrations, models


def separar_nombre_completo(apps, schema_editor):
    Usuario = apps.get_model("usuarios", "Usuario")
    database = schema_editor.connection.alias
    for usuario in Usuario.objects.using(database).only("pk", "nombre").iterator():
        partes = (usuario.nombre or "").split(maxsplit=1)
        nombres = partes[0] if partes else ""
        apellidos = partes[1] if len(partes) > 1 else ""
        Usuario.objects.using(database).filter(pk=usuario.pk).update(
            nombres=nombres,
            apellidos=apellidos,
        )


def combinar_nombre_completo(apps, schema_editor):
    Usuario = apps.get_model("usuarios", "Usuario")
    database = schema_editor.connection.alias
    for usuario in Usuario.objects.using(database).only("pk", "nombres", "apellidos").iterator():
        nombre = " ".join(parte for parte in (usuario.nombres, usuario.apellidos) if parte)
        Usuario.objects.using(database).filter(pk=usuario.pk).update(nombre=nombre)


class Migration(migrations.Migration):
    dependencies = [("usuarios", "0008_retira_google_y_normaliza_telefono")]

    operations = [
        migrations.AddField(
            model_name="usuario",
            name="nombres",
            field=models.CharField(blank=True, max_length=60, null=True),
        ),
        migrations.AddField(
            model_name="usuario",
            name="apellidos",
            field=models.CharField(blank=True, max_length=60, null=True),
        ),
        migrations.RunPython(separar_nombre_completo, combinar_nombre_completo),
        migrations.RemoveField(model_name="usuario", name="nombre"),
    ]
