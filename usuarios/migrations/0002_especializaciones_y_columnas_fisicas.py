from django.db import migrations, models
import django.db.models.deletion


def migrar_roles(apps, schema_editor):
    Usuario = apps.get_model('usuarios', 'Usuario')
    Cliente = apps.get_model('usuarios', 'Cliente')
    Administrador = apps.get_model('usuarios', 'Administrador')
    for usuario in Usuario.objects.all().iterator():
        roles = set(usuario.roles.values_list('name', flat=True))
        if 'cliente' in roles:
            Cliente.objects.get_or_create(usuario_id=usuario.pk)
        if 'administrador' in roles:
            Administrador.objects.get_or_create(usuario_id=usuario.pk)


class Migration(migrations.Migration):
    dependencies = [
        ('usuarios', '0001_initial'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RenameField(model_name='usuario', old_name='email', new_name='correo'),
        migrations.AlterField(model_name='usuario', name='correo', field=models.EmailField(max_length=250, unique=True)),
        migrations.AlterField(model_name='usuario', name='password', field=models.CharField(max_length=255, verbose_name='contraseña', db_column='contrasena')),
        migrations.AlterField(model_name='usuario', name='nombre', field=models.CharField(blank=True, max_length=30)),
        migrations.AlterField(model_name='usuario', name='telefono', field=models.CharField(blank=True, max_length=14)),
        migrations.AddField(model_name='usuario', name='imagen', field=models.CharField(blank=True, max_length=255)),
        migrations.CreateModel(
            name='Cliente',
            fields=[
                ('usuario', models.OneToOneField(db_column='id_usuario', on_delete=django.db.models.deletion.CASCADE, primary_key=True, related_name='cliente', serialize=False, to='usuarios.usuario')),
            ],
            options={'db_table': 'cliente'},
        ),
        migrations.CreateModel(
            name='Administrador',
            fields=[
                ('usuario', models.OneToOneField(db_column='id_usuario', on_delete=django.db.models.deletion.CASCADE, primary_key=True, related_name='administrador', serialize=False, to='usuarios.usuario')),
            ],
            options={'db_table': 'administrador'},
        ),
        migrations.RunPython(migrar_roles, migrations.RunPython.noop),
        migrations.RemoveField(model_name='usuario', name='direccion'),
        migrations.RemoveField(model_name='usuario', name='roles'),
        migrations.AlterModelTable(name='usuario', table='usuario'),
    ]
