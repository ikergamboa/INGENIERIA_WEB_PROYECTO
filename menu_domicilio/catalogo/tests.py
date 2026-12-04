from django.test import TestCase
from django.urls import reverse
from decimal import Decimal

from .models import Plato


class CatalogoTests(TestCase):

    def test_visitante_ve_plato_en_catalogo(self):
        # 1. Preparar un plato en la base de datos de pruebas.
        plato = Plato.objects.create(
            nombre="Pasta de prueba",
            descripcion="Pasta con tomate",
            categoria="PRIMERO",
            precio=Decimal("9.50"),
            calorias=500,
            num_disponible=5,
        )

        # 2. Simular que un visitante abre el catálogo.
        url = reverse("catalogo:menus_disponibles")
        respuesta = self.client.get(url)

        # 3. Comprobar que la página carga y muestra el plato.
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(plato, respuesta.context["platos"])
        self.assertTrue(plato.disponible)
        self.assertContains(respuesta, "Pasta de prueba")
