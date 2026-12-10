from django.conf import settings
from django.db import models
from catalogo.models import Plato
from django.contrib.auth.models import User

# Create your models here.
class Cliente(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    direccion = models.CharField(max_length=200, blank=True)
    telefono = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"Cliente: {self.usuario.get_username()}"

class Pedido(models.Model):
    cliente = models.ForeignKey('Cliente', on_delete=models.CASCADE)
    plato = models.ForeignKey(Plato, on_delete=models.SET_NULL, null=True)
    cantidad = models.IntegerField(default=1)
    fecha_creacion = models.DateTimeField(auto_now_add=True)  # Se guarda la fecha/hora actual al crear el pedido

    def __str__(self):
        return f"Pedido {self.id} - {self.cliente.usuario.username}"


class PedidoMenu(models.Model):
    # Pedido de un menú para un día. El cliente elige libremente los platos y cuántos de cada
    # (por ejemplo, dos primeros y una bebida). Cada plato elegido es una LineaPedidoMenu.

    # Orden y nombres (singular, plural) de las categorías para describir el combo
    CATEGORIAS = [
        ('PRIMERO', 'Primero', 'Primeros'),
        ('SEGUNDO', 'Segundo', 'Segundos'),
        ('POSTRE', 'Postre', 'Postres'),
        ('BEBIDA', 'Bebida', 'Bebidas'),
    ]
    # Máximo de unidades de un mismo plato en un pedido
    MAX_POR_PLATO = 10

    cliente = models.ForeignKey('Cliente', on_delete=models.CASCADE)
    fecha_entrega = models.DateField(verbose_name="Fecha de entrega")
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['fecha_entrega', 'fecha_creacion']

    @classmethod
    def describir_combo(cls, conteo):
        # conteo: {'PRIMERO': 2, 'BEBIDA': 1, ...} -> "2 Primeros + 1 Bebida"
        partes = []
        for clave, singular, plural in cls.CATEGORIAS:
            n = conteo.get(clave, 0)
            if n:
                partes.append(f"{n} {singular if n == 1 else plural}")
        return ' + '.join(partes) or 'Menú vacío'

    @property
    def lineas_ordenadas(self):
        # Líneas ordenadas por categoría (primeros, segundos, postres, bebidas)
        orden = {clave: i for i, (clave, _, _) in enumerate(self.CATEGORIAS)}
        return sorted(
            self.lineas.all(),
            key=lambda l: (orden.get(l.plato.categoria, 99) if l.plato else 100, l.pk),
        )

    @property
    def combo(self):
        conteo = {}
        for linea in self.lineas.all():
            if linea.plato:
                clave = linea.plato.categoria
                conteo[clave] = conteo.get(clave, 0) + linea.cantidad
        return self.describir_combo(conteo)

    @property
    def platos(self):
        # Platos del pedido (uno por línea, sin repetir)
        return [l.plato for l in self.lineas_ordenadas if l.plato]

    @property
    def unidades(self):
        return sum(l.cantidad for l in self.lineas.all())

    @property
    def total(self):
        return sum(l.subtotal for l in self.lineas.all())

    @property
    def calorias(self):
        return sum(l.plato.calorias * l.cantidad for l in self.lineas.all() if l.plato)

    def __str__(self):
        return f"Menú {self.id} - {self.fecha_entrega:%d/%m/%Y}"


class LineaPedidoMenu(models.Model):
    # Un plato dentro de un pedido de menú y cuántas unidades se han pedido
    pedido = models.ForeignKey(PedidoMenu, on_delete=models.CASCADE, related_name='lineas')
    plato = models.ForeignKey(Plato, on_delete=models.SET_NULL, null=True, related_name='+')
    cantidad = models.PositiveIntegerField(default=1, verbose_name="Cantidad")

    class Meta:
        ordering = ['pk']

    @property
    def subtotal(self):
        return self.plato.precio * self.cantidad if self.plato else 0

    def __str__(self):
        nombre = self.plato.nombre if self.plato else 'Plato descatalogado'
        return f"{self.cantidad} x {nombre}"
