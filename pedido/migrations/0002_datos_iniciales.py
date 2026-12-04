from django.db import migrations


def cargar_catalogos(apps, schema_editor):
    Estado = apps.get_model('pedido', 'Estado')
    MetodoPago = apps.get_model('pedido', 'MetodoPago')
    for nombre, orden in (
        ('pendiente', 1), ('confirmado', 2), ('enviado', 3),
        ('entregado', 4), ('cancelado', 99),
    ):
        Estado.objects.get_or_create(nombre=nombre, defaults={'orden': orden})
    for nombre in ('efectivo', 'nequi', 'daviplata'):
        MetodoPago.objects.get_or_create(nombre=nombre)


class Migration(migrations.Migration):
    dependencies = [('pedido', '0001_initial')]
    operations = [migrations.RunPython(cargar_catalogos, migrations.RunPython.noop)]
