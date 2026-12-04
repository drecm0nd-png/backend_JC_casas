from decimal import Decimal

from django.db import migrations


def cargar_configuracion_y_categorias(apps, schema_editor):
    Configuracion = apps.get_model('menu', 'Configuracion')
    Categoria = apps.get_model('menu', 'Categoria')
    Configuracion.objects.update_or_create(clave='precio_almuerzo', defaults={'valor': Decimal('12000')})
    Configuracion.objects.update_or_create(clave='costo_envio', defaults={'valor': Decimal('1500')})
    for nombre in ('principio', 'acompañamiento', 'proteína'):
        Categoria.objects.get_or_create(nombre=nombre)


class Migration(migrations.Migration):
    dependencies = [('menu', '0001_initial')]
    operations = [migrations.RunPython(cargar_configuracion_y_categorias, migrations.RunPython.noop)]
