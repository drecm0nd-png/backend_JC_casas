from collections import Counter
from decimal import Decimal

from django.db import transaction

from menu.models import Adicional, Configuracion, Ingrediente, Menu, MenuDetalle


class ErrorReglaMenu(ValueError):
    pass


def obtener_configuracion(clave):
    try:
        return Configuracion.objects.get(pk=clave).valor
    except Configuracion.DoesNotExist as exc:
        raise ErrorReglaMenu(f'No existe la configuración {clave}.') from exc


def obtener_menu_del_dia(fecha):
    try:
        return Menu.objects.get(fecha=fecha)
    except Menu.DoesNotExist as exc:
        raise ErrorReglaMenu('No existe menú para esa fecha.') from exc


def obtener_menu(menu_id):
    menu_id = getattr(menu_id, 'pk', menu_id)
    try:
        return Menu.objects.get(pk=menu_id)
    except Menu.DoesNotExist as exc:
        raise ErrorReglaMenu('El menú no existe.') from exc


def obtener_adicional(adicional_id):
    try:
        return Adicional.objects.get(pk=adicional_id)
    except Adicional.DoesNotExist as exc:
        raise ErrorReglaMenu('El adicional no existe.') from exc


def validar_ingredientes_menu(*, menu, codigos):
    codigos = list(codigos)
    if len(codigos) != 3 or len(set(codigos)) != 3:
        raise ErrorReglaMenu('Cada almuerzo debe elegir tres ingredientes distintos.')
    categorias_menu = set(menu.categorias.values_list('id', flat=True))
    if len(categorias_menu) != 3:
        raise ErrorReglaMenu('El menú debe ofrecer exactamente tres categorías.')
    detalles = list(
        MenuDetalle.objects.filter(menu=menu, ingrediente__codigo__in=codigos)
        .select_related('categoria', 'ingrediente')
    )
    if len(detalles) != 3 or {d.ingrediente.codigo for d in detalles} != set(codigos):
        raise ErrorReglaMenu('Los ingredientes deben estar ofrecidos en el menú seleccionado.')
    categorias = {d.categoria_id for d in detalles}
    if categorias != categorias_menu or len(categorias) != 3:
        raise ErrorReglaMenu('El almuerzo debe tener una elección de cada categoría del menú.')
    if any(d.categoria_id != d.ingrediente.categoria_id or not d.ingrediente.disponibilidad for d in detalles):
        raise ErrorReglaMenu('Hay ingredientes no disponibles o con categoría incorrecta.')
    return detalles


@transaction.atomic
def descontar_existencias(*, codigos):
    cantidades = Counter(codigos)
    ingredientes = {
        ingrediente.codigo: ingrediente
        for ingrediente in Ingrediente.objects.select_for_update().filter(codigo__in=cantidades).order_by('codigo')
    }
    if set(ingredientes) != set(cantidades):
        raise ErrorReglaMenu('Uno o más ingredientes ya no existen.')
    for codigo, unidades_almuerzo in cantidades.items():
        ingrediente = ingredientes[codigo]
        requerido = ingrediente.consumo_por_almuerzo * unidades_almuerzo
        if (not ingrediente.disponibilidad or ingrediente.cantidad is None
                or ingrediente.cantidad < requerido):
            raise ErrorReglaMenu(f'No hay existencias suficientes de {ingrediente.nombre}.')
    for codigo, unidades_almuerzo in cantidades.items():
        ingrediente = ingredientes[codigo]
        ingrediente.cantidad -= ingrediente.consumo_por_almuerzo * unidades_almuerzo
        ingrediente.save(update_fields=('cantidad',))


def precio_configurado(clave):
    valor = obtener_configuracion(clave)
    if valor < Decimal('0'):
        raise ErrorReglaMenu(f'La configuración {clave} no puede ser negativa.')
    return valor
