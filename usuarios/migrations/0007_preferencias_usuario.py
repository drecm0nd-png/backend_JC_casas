from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('usuarios', '0006_usuario_google_sub')]

    operations = [
        migrations.CreateModel(
            name='PreferenciasUsuario',
            fields=[
                ('usuario', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, primary_key=True, related_name='preferencias', serialize=False, to='usuarios.usuario')),
                ('idioma', models.CharField(default='es', max_length=5)),
                ('moneda', models.CharField(default='COP', max_length=3)),
                ('formato_hora', models.CharField(default='12', max_length=2)),
                ('pantalla_inicio', models.CharField(default='dashboard', max_length=20)),
                ('alertas_pedidos', models.BooleanField(default=True)),
                ('sonido_pedidos', models.BooleanField(default=True)),
                ('avisos_cancelacion', models.BooleanField(default=True)),
                ('avisos_reservas', models.BooleanField(default=True)),
                ('avisos_inventario_bajo', models.BooleanField(default=True)),
                ('reporte_semanal', models.BooleanField(default=False)),
            ],
            options={'db_table': 'preferencias_usuario'},
        ),
    ]
