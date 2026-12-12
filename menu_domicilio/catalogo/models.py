from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

# Create your models here.

class Plato(models.Model):

    CATEGORIAS = [
    ('PRIMERO', 'Primer plato'),
    ('SEGUNDO', 'Segundo plato'),
    ('POSTRE', 'Postre'),
    ('BEBIDA', 'Bebida'),]

    nombre = models.CharField(max_length=100, verbose_name="Nombre")
    descripcion = models.TextField(blank=True, null=True, verbose_name="Descripción")
    categoria = models.CharField(max_length=20, choices=CATEGORIAS, verbose_name="Categoría")
    # El precio no puede ser negativo (vale para todos los formularios, también el de /admin/)
    precio = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Precio (€)",
                                 validators=[MinValueValidator(Decimal('0'), message="El precio no puede ser negativo.")])
    calorias = models.PositiveIntegerField(verbose_name="Calorías (kcal)")
    num_disponible = models.PositiveIntegerField(default=0, verbose_name="Número disponible")
    # es obligatorio poner la imagen
    imagen = models.ImageField(upload_to='platos/', null=True, verbose_name="Imagen")

    # para saber si un plato está disponible 
    @property
    def disponible(self):
        return self.num_disponible > 0

    def __str__(self):
        return f"{self.nombre}"

class MenuDia(models.Model):
    # Menú de un día concreto con un precio cerrado.
    # La cocina elige exactamente 3 primeros, 3 segundos y 3 postres, y las bebidas que quiera ofrecer.
    PLATOS_POR_CATEGORIA = 3

    # Lo que puede elegir el cliente dentro del menú:
    MAX_PRINCIPALES = 2   # como mucho 2 platos entre primeros y segundos (2 primeros, 2 segundos o 1 y 1)
    MAX_POSTRES = 1
    MAX_BEBIDAS = 1

    fecha = models.DateField(unique=True, verbose_name="Fecha")
    precio = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Precio del menú (€)",
                                 validators=[MinValueValidator(Decimal('0.01'))])
    platos = models.ManyToManyField(Plato, related_name='menus', verbose_name="Platos del menú")

    class Meta:
        ordering = ['fecha']

    def platos_de(self, categoria):
        # Platos de una categoría que todavía tienen stock (los agotados no se muestran)
        return self.platos.filter(categoria=categoria, num_disponible__gt=0)

    def __str__(self):
        return f"Menú del {self.fecha:%d/%m/%Y}"
