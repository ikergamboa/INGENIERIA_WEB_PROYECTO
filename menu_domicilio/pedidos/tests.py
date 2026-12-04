# Las comprobaciones de la API se realizan manualmente desde Postman.

from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from catalogo.models import Plato
from .models import Cliente, Pedido

class PedidosTests(TestCase):

    def setUp(self):
        self.password = "Clave123"

        self.user_uno = User.objects.create_user(
            username="cliente_uno",
            email="uno@test.com",
            password=self.password,
        )
        self.cliente_uno, _ = Cliente.objects.get_or_create(usuario=self.user_uno)

        self.user_dos = User.objects.create_user(
            username="cliente_dos",
            email="dos@test.com",
            password=self.password,
        )
        self.cliente_dos, _ = Cliente.objects.get_or_create(usuario=self.user_dos)

        self.plato = Plato.objects.create(
            nombre="Lasaña de carne",
            descripcion="Casera",
            categoria="SEGUNDO",
            precio=Decimal("10.00"),
            calorias=620,
            num_disponible=5,
        )

    def test_pedidos_cliente(self):
        # Comprobar que solo se muestran los pedidos del cliente autenticado y no los de otros clientes.
        Pedido.objects.create(
            cliente=self.cliente_uno,
            plato=self.plato,
            cantidad=1,
        )
        Pedido.objects.create(
            cliente=self.cliente_dos,
            plato=self.plato,
            cantidad=3,
        )

        # Inicia sesión como cliente_uno y revisa mis_pedidos.html.
        self.client.force_login(self.user_uno)
        respuesta = self.client.get(reverse("pedidos:mis_pedidos"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Lasaña de carne")
        self.assertEqual(len(respuesta.context["pedidos"]), 1)
        self.assertEqual(respuesta.context["pedidos"][0].cliente, self.cliente_uno)

    def test_pedido_valido(self):
        # comprobar que se guarda el pedido correctamente y se actualiza el número de platos disponibles.
        self.client.force_login(self.user_uno)
        respuesta = self.client.post(
            reverse("pedidos:hacer_pedido", args=[self.plato.id]),
            {"cantidad": 2},
        )

        self.assertRedirects(respuesta, reverse("pedidos:mis_pedidos"))
        self.assertEqual(Pedido.objects.filter(cliente=self.cliente_uno).count(), 1)

        self.plato.refresh_from_db()
        self.assertEqual(self.plato.num_disponible, 3)

    def test_pedido_sinstock(self):
        # compueba que si la cantidad es 0 o mayor que el número de platos disponibles, no se guarda el pedido.
        self.client.force_login(self.user_uno)
        respuesta = self.client.post(
            reverse("pedidos:hacer_pedido", args=[self.plato.id]),
            {"cantidad": 10},
        )

        self.assertEqual(Pedido.objects.count(), 0)
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.num_disponible, 5)
        self.assertIn(respuesta.status_code, [200, 302])