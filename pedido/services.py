from decimal import Decimal

from django.db import transaction
from menu import services as menu_services
from pedido.models import (
    Almuerzo, AlmuerzoAdicional, AlmuerzoDetalle, Comanda, Estado, MetodoPago,
    Pedido, PedidoEstado,
)


class ErrorReglaPedido(ValueError):
    pass


ESTADOS = {
    'pendiente': 1,
    'confirmado': 2,
    'enviado': 3,
    'entregado': 4,
    'cancelado': 99,
}


def _estado(nombre):
    try:
        return Estado.objects.get(nombre=nombre)
    except Estado.DoesNotExist as exc:
        raise ErrorReglaPedido(f'No está configurado el estado {nombre}.') from exc


def _estado_actual(pedido):
    entrada = pedido.historial.select_related('estado').order_by('-estado__orden').first()
    return entrada.estado if entrada else None


def _registrar_estado(pedido, nombre):
    estado = _estado(nombre)
    actual = _estado_actual(pedido)
    if actual and actual.nombre == 'cancelado':
        raise ErrorReglaPedido('El pedido cancelado es terminal.')
    if nombre == 'cancelado':
        if not actual or actual.nombre not in {'pendiente', 'confirmado'}:
            raise ErrorReglaPedido('Solo se puede cancelar un pedido pendiente o confirmado.')
    elif not actual or estado.orden != actual.orden + 1:
        raise ErrorReglaPedido('La transición de estado está fuera de orden.')
    PedidoEstado.objects.create(pedido=pedido, estado=estado)


@transaction.atomic
def crear_pedido(*, cliente, direccion, metodo_pago, almuerzos, notas=''):
    if not direccion.strip():
        raise ErrorReglaPedido('La dirección es obligatoria.')
    if not almuerzos:
        raise ErrorReglaPedido('El pedido debe contener al menos un almuerzo.')
    if isinstance(metodo_pago, str):
        try:
            metodo_pago = MetodoPago.objects.get(nombre__iexact=metodo_pago.strip())
        except MetodoPago.DoesNotExist as exc:
            raise ErrorReglaPedido('El método de pago no está permitido.') from exc
    costo_envio = menu_services.precio_configurado('costo_envio')
    precio_almuerzo = menu_services.precio_configurado('precio_almuerzo')
    pedido = Pedido.objects.create(
        cliente=cliente,
        metodo_pago=metodo_pago,
        costo_envio=costo_envio,
        direccion=direccion.strip(),
        notas=notas.strip(),
    )
    PedidoEstado.objects.create(pedido=pedido, estado=_estado('pendiente'))
    for datos in almuerzos:
        menu = menu_services.obtener_menu(datos['menu'])
        codigos = list(datos['ingredientes'])
        detalles = menu_services.validar_ingredientes_menu(menu=menu, codigos=codigos)
        almuerzo = Almuerzo.objects.create(pedido=pedido, menu=menu, precio_aplicado=precio_almuerzo)
        AlmuerzoDetalle.objects.bulk_create([
            AlmuerzoDetalle(
                almuerzo=almuerzo,
                menu=menu,
                categoria_id=detalle.categoria_id,
                ingrediente=detalle.ingrediente,
            )
            for detalle in detalles
        ])
        for adicional_dato in datos.get('adicionales', []):
            adicional_id = getattr(adicional_dato, 'pk', adicional_dato)
            adicional = menu_services.obtener_adicional(adicional_id)
            AlmuerzoAdicional.objects.create(
                almuerzo=almuerzo, adicional=adicional, precio_aplicado=adicional.precio,
            )
    return pedido


@transaction.atomic
def confirmar_pedido(*, pedido_id):
    try:
        pedido = Pedido.objects.select_for_update().get(pk=pedido_id)
    except Pedido.DoesNotExist as exc:
        raise ErrorReglaPedido('El pedido no existe.') from exc
    if _estado_actual(pedido) is None or _estado_actual(pedido).nombre != 'pendiente':
        raise ErrorReglaPedido('Solo se puede confirmar un pedido pendiente.')
    almuerzos = list(pedido.almuerzos.select_related('menu').prefetch_related('detalles__ingrediente', 'adicionales__adicional'))
    if not almuerzos:
        raise ErrorReglaPedido('El pedido no tiene almuerzos.')
    codigos = []
    for almuerzo in almuerzos:
        detalles = list(almuerzo.detalles.all())
        menu_services.validar_ingredientes_menu(
            menu=almuerzo.menu,
            codigos=[detalle.ingrediente.codigo for detalle in detalles],
        )
        codigos.extend(detalle.ingrediente.codigo for detalle in detalles)
    menu_services.descontar_existencias(codigos=codigos)
    total = sum((almuerzo.precio_aplicado for almuerzo in almuerzos), Decimal('0'))
    total += sum((ad.precio_aplicado for almuerzo in almuerzos for ad in almuerzo.adicionales.all()), Decimal('0'))
    total += pedido.costo_envio
    pedido.precio_total = total
    pedido.save(update_fields=('precio_total',))
    Comanda.objects.create(pedido=pedido)
    _registrar_estado(pedido, 'confirmado')
    return pedido


@transaction.atomic
def cambiar_estado(*, pedido_id, nuevo_estado):
    try:
        pedido = Pedido.objects.select_for_update().get(pk=pedido_id)
    except Pedido.DoesNotExist as exc:
        raise ErrorReglaPedido('El pedido no existe.') from exc
    if nuevo_estado not in ESTADOS or nuevo_estado == 'confirmado':
        raise ErrorReglaPedido('El estado solicitado no está permitido.')
    _registrar_estado(pedido, nuevo_estado)
    return pedido


def estado_actual(pedido):
    estado = _estado_actual(pedido)
    return estado.nombre if estado else None
