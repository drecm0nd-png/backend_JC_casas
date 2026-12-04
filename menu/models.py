from django.db import models


class Configuracion(models.Model):
    clave = models.CharField(max_length=50, primary_key=True)
    valor = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'configuracion'


class Categoria(models.Model):
    nombre = models.CharField(max_length=30, unique=True)

    class Meta:
        db_table = 'categoria'
        ordering = ('id',)

    def __str__(self):
        return self.nombre


class Ingrediente(models.Model):
    codigo = models.CharField(max_length=10, unique=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name='ingredientes')
    nombre = models.CharField(max_length=45)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    unidad_medida = models.CharField(max_length=100, blank=True)
    consumo_por_almuerzo = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    disponibilidad = models.BooleanField(default=True)

    class Meta:
        db_table = 'ingrediente'
        ordering = ('nombre',)
        # La clave única compuesta (categoría, PK Django) es destino de una FK física desde MenuDetalle.
        # Django ORM no representa esa FK compuesta; se instala en una migración PostgreSQL.
        constraints = [
            models.UniqueConstraint(fields=('categoria', 'id'), name='uq_ingrediente_categoria_id'),
        ]

    def __str__(self):
        return self.nombre


class Menu(models.Model):
    fecha = models.DateField(unique=True)
    administrador = models.ForeignKey('usuarios.Administrador', on_delete=models.PROTECT, related_name='menus')
    categorias = models.ManyToManyField(Categoria, through='MenuCategoria', related_name='menus')
    ingredientes = models.ManyToManyField(Ingrediente, through='MenuDetalle', related_name='menus')

    class Meta:
        db_table = 'menu'
        ordering = ('-fecha',)

    def __str__(self):
        return str(self.fecha)


class MenuCategoria(models.Model):
    menu = models.ForeignKey(Menu, on_delete=models.PROTECT)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)

    class Meta:
        db_table = 'menu_categoria'
        # El par único actúa como destino de la FK compuesta de MenuDetalle.
        constraints = [models.UniqueConstraint(fields=('menu', 'categoria'), name='uq_menu_categoria')]


class MenuDetalle(models.Model):
    menu = models.ForeignKey(Menu, on_delete=models.PROTECT)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)
    ingrediente = models.ForeignKey(Ingrediente, on_delete=models.PROTECT)

    class Meta:
        db_table = 'menu_detalle'
        # Sus FKs compuestas garantizan que la categoría pertenezca al menú y al ingrediente.
        # Las restricciones se crean con SQL PostgreSQL en migraciones; estos campos individuales
        # conservan relaciones ORM cómodas y no sustituyen las reglas compuestas de la BD.
        constraints = [
            models.UniqueConstraint(fields=('menu', 'categoria', 'ingrediente'), name='uq_menu_detalle'),
        ]


class Adicional(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=255)
    precio = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'adicional'
        ordering = ('nombre',)

    def __str__(self):
        return self.nombre
