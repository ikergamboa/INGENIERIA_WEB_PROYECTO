# Tests de los menús del día: platos libres con cantidades, bebidas, stock, Mis Pedidos y panel de cocina.

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogo.models import Plato, MenuDia
from .models import PedidoMenu, LineaPedidoMenu


class MenuDiaTests(TestCase):

    def setUp(self):
        self.cliente = User.objects.create_user(username="cliente_menu", password="Clave123")
        self.cocina = User.objects.create_user(username="cocina_menu", password="Clave123", is_staff=True)

        def plato(nombre, categoria, stock=5, precio="5.00"):
            return Plato.objects.create(nombre=nombre, categoria=categoria, precio=Decimal(precio),
                                        calorias=300, num_disponible=stock)

        self.primero = plato("Ensalada", "PRIMERO")
        self.primero2 = plato("Lentejas", "PRIMERO")
        self.segundo = plato("Merluza", "SEGUNDO")
        self.postre = plato("Flan", "POSTRE")
        self.bebida = plato("Agua", "BEBIDA", precio="1.50")
        self.agotado = plato("Sopa agotada", "PRIMERO", stock=0)
        self.fuera_menu = plato("Paella", "SEGUNDO")

        self.fecha = timezone.localdate() + timedelta(days=1)
        self.menu = MenuDia.objects.create(fecha=self.fecha)
        self.menu.platos.set([self.primero, self.primero2, self.segundo, self.postre, self.bebida, self.agotado])
        self.url_pedir = reverse("pedidos:pedir_menu", args=[self.fecha.year, self.fecha.month, self.fecha.day])
        self.url_dia = reverse("catalogo:menu_dia", args=[self.fecha.year, self.fecha.month, self.fecha.day])

    def pedir(self, **cantidades):
        datos = {f"cantidad_{plato.id}": n for plato, n in cantidades.values()}
        return self.client.post(self.url_pedir, datos)

    def crear_pedido(self, *lineas):
        pedido = PedidoMenu.objects.create(cliente=self.cliente.cliente, fecha_entrega=self.fecha)
        for plato, cantidad in lineas:
            LineaPedidoMenu.objects.create(pedido=pedido, plato=plato, cantidad=cantidad)
        return pedido

    def test_menu_muestra_bebidas_y_boton_pedir_ya(self):
        self.client.force_login(self.cliente)
        respuesta = self.client.get(self.url_dia)
        self.assertContains(respuesta, "Bebidas")
        self.assertContains(respuesta, "Agua")
        self.assertContains(respuesta, "Pedir ya")
        self.assertNotContains(respuesta, "Menú Completo")

    def test_dos_primeros_y_bebida_crea_pedido_y_resta_stock(self):
        self.client.force_login(self.cliente)
        respuesta = self.pedir(a=(self.primero, 2), b=(self.bebida, 1), c=(self.segundo, 0))

        pedido = PedidoMenu.objects.get()
        self.assertRedirects(respuesta, reverse("pedidos:detalle_menu", args=[pedido.id]))
        self.assertEqual(pedido.combo, "2 Primeros + 1 Bebida")
        self.assertEqual(pedido.total, Decimal("11.50"))
        self.assertEqual(pedido.unidades, 3)
        self.primero.refresh_from_db()
        self.bebida.refresh_from_db()
        self.segundo.refresh_from_db()
        self.assertEqual(self.primero.num_disponible, 3)
        self.assertEqual(self.bebida.num_disponible, 4)
        self.assertEqual(self.segundo.num_disponible, 5)

    def test_cualquier_combinacion_es_valida(self):
        # Antes "solo postre" no estaba permitido; ahora el cliente elige lo que quiera
        self.client.force_login(self.cliente)
        self.pedir(a=(self.postre, 1), b=(self.primero, 1), c=(self.primero2, 1))
        self.assertEqual(PedidoMenu.objects.get().combo, "2 Primeros + 1 Postre")

    def test_pedido_vacio_no_se_crea(self):
        self.client.force_login(self.cliente)
        respuesta = self.pedir(a=(self.primero, 0))
        self.assertRedirects(respuesta, self.url_dia + "?error=vacio", fetch_redirect_response=False)
        self.assertEqual(PedidoMenu.objects.count(), 0)

    def test_mas_cantidad_que_stock(self):
        self.client.force_login(self.cliente)
        respuesta = self.pedir(a=(self.primero, 6))
        self.assertRedirects(respuesta, self.url_dia + "?error=stock", fetch_redirect_response=False)
        self.assertEqual(PedidoMenu.objects.count(), 0)
        self.primero.refresh_from_db()
        self.assertEqual(self.primero.num_disponible, 5)

    def test_cantidad_no_valida_o_plato_fuera_del_menu(self):
        self.client.force_login(self.cliente)
        self.pedir(a=(self.primero, -1))
        self.pedir(a=(self.fuera_menu, 1))
        self.client.post(self.url_pedir, {f"cantidad_{self.primero.id}": "abc"})
        self.assertEqual(PedidoMenu.objects.count(), 0)

    def test_plato_agotado_no_aparece_ni_se_puede_pedir(self):
        respuesta = self.client.get(self.url_dia)
        self.assertContains(respuesta, "Ensalada")
        self.assertNotContains(respuesta, "Sopa agotada")

        self.client.force_login(self.cliente)
        self.pedir(a=(self.agotado, 1))
        self.assertEqual(PedidoMenu.objects.count(), 0)

    def test_mis_pedidos_agrupa_por_dia(self):
        self.crear_pedido((self.segundo, 2))
        self.client.force_login(self.cliente)
        respuesta = self.client.get(reverse("pedidos:mis_pedidos"))
        self.assertContains(respuesta, self.fecha.strftime("%d/%m/%Y"))
        self.assertContains(respuesta, "2× Merluza")

    def test_cocina_ve_pedidos_anonimizados(self):
        self.crear_pedido((self.primero, 1), (self.bebida, 2))
        self.client.force_login(self.cocina)
        respuesta = self.client.get(reverse("gestion:pedidos_cocina"))
        self.assertContains(respuesta, "Ensalada")
        self.assertContains(respuesta, "2 × Agua")
        self.assertNotContains(respuesta, "cliente_menu")

    def test_cuadro_mando_suma_cantidades(self):
        self.crear_pedido((self.primero, 2))
        self.crear_pedido((self.primero, 1), (self.bebida, 1))
        self.client.force_login(self.cocina)
        respuesta = self.client.get(reverse("gestion:cuadro_mando"))
        self.assertEqual(respuesta.context["platos_servidos"], 4)
        self.assertEqual(respuesta.context["ranking"][0]["plato"], self.primero)
        self.assertEqual(respuesta.context["ranking"][0]["veces"], 3)

    def test_cocina_no_puede_pedir(self):
        self.client.force_login(self.cocina)
        self.pedir(a=(self.primero, 1))
        self.assertEqual(PedidoMenu.objects.count(), 0)
