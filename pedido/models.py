from django.db import models


class MetodoPago(models.Model):
    nombre = models.CharField(max_length=45, unique=True)

    class Meta:
        db_table = 'metodo_pago'
        ordering = ('nombre',)

    def __str__(self):
        return self.nombre


class Estado(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    orden = models.SmallIntegerField(unique=True)

    class Meta:
        db_table = 'estado'
        ordering = ('orden',)

    def __str__(self):
        return self.nombre


class Pedido(models.Model):
    cliente = models.ForeignKey('usuarios.Cliente', on_delete=models.PROTECT, related_name='pedidos')
    metodo_pago = models.ForeignKey(MetodoPago, on_delete=models.PROTECT, related_name='pedidos')
    costo_envio = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    precio_total = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    direccion = models.CharField(max_length=255)
    notas = models.CharField(max_length=255, blank=True)
    estados = models.ManyToManyField(Estado, through='PedidoEstado', related_name='pedidos')
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'pedido'
        ordering = ('creado_en', 'id')

    @property
    def estado_actual(self):
        return self.historial.select_related('estado').order_by('-estado__orden').first()

    def __str__(self):
        return f'Pedido {self.pk}'


class PedidoEstado(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.PROTECT, related_name='historial')
    estado = models.ForeignKey(Estado, on_delete=models.PROTECT, related_name='historial')
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'pedido_estado'
        constraints = [models.UniqueConstraint(fields=('pedido', 'estado'), name='uq_pedido_estado')]
        ordering = ('fecha', 'id')


class Almuerzo(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.PROTECT, related_name='almuerzos')
    menu = models.ForeignKey('menu.Menu', on_delete=models.PROTECT, related_name='almuerzos_pedidos')
    precio_aplicado = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'almuerzo'
        # Este par único permite que AlmuerzoDetalle referencie el almuerzo junto con su menú.
        constraints = [
            models.UniqueConstraint(fields=('id', 'menu'), name='uq_almuerzo_id_menu'),
        ]


class AlmuerzoDetalle(models.Model):
    almuerzo = models.ForeignKey(Almuerzo, on_delete=models.PROTECT, related_name='detalles')
    menu = models.ForeignKey('menu.Menu', on_delete=models.PROTECT)
    categoria = models.ForeignKey('menu.Categoria', on_delete=models.PROTECT)
    ingrediente = models.ForeignKey('menu.Ingrediente', on_delete=models.PROTECT)

    class Meta:
        db_table = 'almuerzo_detalle'
        # Las FKs compuestas aseguran que el menú y la selección existan en MenuDetalle.
        # Django ORM no las declara; se agregan como restricciones físicas PostgreSQL.
        constraints = [models.UniqueConstraint(fields=('almuerzo', 'categoria'), name='uq_almuerzo_categoria')]


class AlmuerzoAdicional(models.Model):
    almuerzo = models.ForeignKey(Almuerzo, on_delete=models.PROTECT, related_name='adicionales')
    adicional = models.ForeignKey('menu.Adicional', on_delete=models.PROTECT)
    precio_aplicado = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'almuerzo_adicional'
        constraints = [models.UniqueConstraint(fields=('almuerzo', 'adicional'), name='uq_almuerzo_adicional')]


class Comanda(models.Model):
    pedido = models.OneToOneField(Pedido, on_delete=models.PROTECT, related_name='comanda')
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'comanda'
