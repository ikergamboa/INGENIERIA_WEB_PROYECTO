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
    # Pedido de un menú para un día: primero, segundo y/o postre (según el combo elegido)

    # Combos permitidos: (primero, segundo, postre)
    COMBOS = {
        (True, True, True): 'Primero + Segundo + Postre',
        (True, False, True): 'Primero + Postre',
        (True, True, False): 'Primero + Segundo',
        (False, True, True): 'Segundo + Postre',
        (True, False, False): 'Primero',
        (False, True, False): 'Segundo',
    }

    cliente = models.ForeignKey('Cliente', on_delete=models.CASCADE)
    fecha_entrega = models.DateField(verbose_name="Fecha de entrega")
    primero = models.ForeignKey(Plato, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    segundo = models.ForeignKey(Plato, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    postre = models.ForeignKey(Plato, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['fecha_entrega', 'fecha_creacion']

    @classmethod
    def nombre_combo(cls, primero, segundo, postre):
        # Devuelve el nombre del combo o None si la combinación no está permitida
        return cls.COMBOS.get((bool(primero), bool(segundo), bool(postre)))

    @property
    def combo(self):
        return self.nombre_combo(self.primero_id, self.segundo_id, self.postre_id) or 'Menú'

    @property
    def platos(self):
        return [p for p in (self.primero, self.segundo, self.postre) if p]

    @property
    def total(self):
        return sum(p.precio for p in self.platos)

    @property
    def calorias(self):
        return sum(p.calorias for p in self.platos)

    def __str__(self):
        return f"Menú {self.id} - {self.fecha_entrega:%d/%m/%Y}"
