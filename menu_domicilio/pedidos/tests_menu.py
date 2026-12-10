# Tests de los menús del día: combos permitidos, stock, Mis Pedidos y panel de cocina.

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogo.models import Plato, MenuDia
from .models import PedidoMenu


class MenuDiaTests(TestCase):

    def setUp(self):
        self.cliente = User.objects.create_user(username="cliente_menu", password="Clave123")
        self.cocina = User.objects.create_user(username="cocina_menu", password="Clave123", is_staff=True)

        def plato(nombre, categoria, stock=5):
            return Plato.objects.create(nombre=nombre, categoria=categoria, precio=Decimal("5.00"),
                                        calorias=300, num_disponible=stock)

        self.primero = plato("Ensalada", "PRIMERO")
        self.segundo = plato("Merluza", "SEGUNDO")
        self.postre = plato("Flan", "POSTRE")
        self.agotado = plato("Sopa agotada", "PRIMERO", stock=0)

        self.fecha = timezone.localdate() + timedelta(days=1)
        self.menu = MenuDia.objects.create(fecha=self.fecha)
        self.menu.platos.set([self.primero, self.segundo, self.postre, self.agotado])
        self.url_pedir = reverse("pedidos:pedir_menu", args=[self.fecha.year, self.fecha.month, self.fecha.day])

    def test_combo_valido_crea_pedido_y_resta_stock(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.post(self.url_pedir, {"primero": self.primero.id, "segundo": "", "postre": self.postre.id})

        pedido = PedidoMenu.objects.get()
        self.assertRedirects(respuesta, reverse("pedidos:detalle_menu", args=[pedido.id]))
        self.assertEqual(pedido.combo, "Primero + Postre")
        self.primero.refresh_from_db()
        self.assertEqual(self.primero.num_disponible, 4)

    def test_combo_no_permitido(self):
        # Solo postre no es un combo válido
        self.client.force_login(self.cliente)
        self.client.post(self.url_pedir, {"primero": "", "segundo": "", "postre": self.postre.id})
        self.assertEqual(PedidoMenu.objects.count(), 0)
        self.postre.refresh_from_db()
        self.assertEqual(self.postre.num_disponible, 5)

    def test_plato_agotado_no_aparece_ni_se_puede_pedir(self):
        url_dia = reverse("catalogo:menu_dia", args=[self.fecha.year, self.fecha.month, self.fecha.day])
        respuesta = self.client.get(url_dia)
        self.assertContains(respuesta, "Ensalada")
        self.assertNotContains(respuesta, "Sopa agotada")

        self.client.force_login(self.cliente)
        self.client.post(self.url_pedir, {"primero": self.agotado.id})
        self.assertEqual(PedidoMenu.objects.count(), 0)

    def test_mis_pedidos_agrupa_por_dia(self):
        PedidoMenu.objects.create(cliente=self.cliente.cliente, fecha_entrega=self.fecha, segundo=self.segundo)
        self.client.force_login(self.cliente)
        respuesta = self.client.get(reverse("pedidos:mis_pedidos"))
        self.assertContains(respuesta, self.fecha.strftime("%d/%m/%Y"))
        self.assertContains(respuesta, "Merluza")

    def test_cocina_ve_pedidos_anonimizados(self):
        PedidoMenu.objects.create(cliente=self.cliente.cliente, fecha_entrega=self.fecha, primero=self.primero)
        self.client.force_login(self.cocina)
        respuesta = self.client.get(reverse("gestion:pedidos_cocina"))
        self.assertContains(respuesta, "Ensalada")
        self.assertNotContains(respuesta, "cliente_menu")

    def test_cocina_no_puede_pedir(self):
        self.client.force_login(self.cocina)
        self.client.post(self.url_pedir, {"primero": self.primero.id})
        self.assertEqual(PedidoMenu.objects.count(), 0)
