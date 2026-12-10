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
    precio = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Precio (€)")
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
    # Menú de un día concreto: la cocina elige hasta 3 primeros, 3 segundos, 3 postres y 3 bebidas
    MAX_POR_CATEGORIA = 3

    fecha = models.DateField(unique=True, verbose_name="Fecha")
    platos = models.ManyToManyField(Plato, related_name='menus', verbose_name="Platos del menú")

    class Meta:
        ordering = ['fecha']

    def platos_de(self, categoria):
        # Platos de una categoría que todavía tienen stock (los agotados no se muestran)
        return self.platos.filter(categoria=categoria, num_disponible__gt=0)

    def __str__(self):
        return f"Menú del {self.fecha:%d/%m/%Y}"
