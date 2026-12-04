import io
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile

from django.test import TestCase
from decimal import Decimal
from django.urls import reverse
from django.contrib.auth.models import User

from catalogo.models import Plato
from pedidos.models import Cliente

# Create your tests here.
class GestionTests(TestCase):
    
    def setUp(self):
        self.password = "Clave1234"
        self.cliente_user = User.objects.create_user(
            username="cliente_test",
            email="cliente@test.com",
            password=self.password,
        )
        Cliente.objects.get_or_create(usuario=self.cliente_user)

        self.staff_user = User.objects.create_user(
            username="cocina_test",
            email="cocina@test.com",
            password=self.password,
            is_staff=True,
        )

        self.plato = Plato.objects.create(
            nombre="Tortilla de patatas",
            descripcion="Casera",
            categoria="SEGUNDO",
            precio=Decimal("7.50"),
            calorias=490,
            num_disponible=4,
        )

    def test_login_logout(self):
        #Comprobar que un usuario puede iniciar sesión y cerrar sesión correctamente.
        resp_login = self.client.post(
            reverse("gestion:login"),
            {"username": "cliente_test", "password": self.password},
        )
        self.assertRedirects(resp_login, reverse("catalogo:menus_disponibles"))

        resp_logout = self.client.get(reverse("gestion:logout"))
        self.assertRedirects(resp_logout, reverse("gestion:login"))

    def _crear_imagen_test(self, nombre="plato.jpg"):
        buffer = io.BytesIO()
        Image.new("RGB", (10, 10), color="red").save(buffer, format="JPEG")
        buffer.seek(0)
        return SimpleUploadedFile(nombre, buffer.read(), content_type="image/jpeg")

    def test_crear_plato(self):
        # Comprobar que un usuario con permisos de cocina puede crear, editar y borrar un plato.
        self.client.force_login(self.staff_user)

        resp_crear = self.client.post(
            reverse("gestion:crear_plato"),
            {
                "nombre": "Sopa de pescado",
                "descripcion": "Caliente",
                "precio": "8.20",
                "categoria": "PRIMERO",
                "calorias": 340,
                "num_disponible": 6,
                "imagen": self._crear_imagen_test("crear.jpg"),
            },
        )
        self.assertRedirects(resp_crear, reverse("gestion:panel_cocina"))
        plato = Plato.objects.get(nombre="Sopa de pescado")

        resp_editar = self.client.post(
            reverse("gestion:editar_plato", args=[plato.pk]),
            {
                "nombre": "Sopa de pescado especial",
                "descripcion": "Con marisco",
                "precio": "9.00",
                "categoria": "PRIMERO",
                "calorias": 390,
                "num_disponible": 3,
                "imagen": self._crear_imagen_test("editar.jpg"),
            },
        )
        self.assertRedirects(resp_editar, reverse("gestion:panel_cocina"))
        plato.refresh_from_db()
        self.assertEqual(plato.nombre, "Sopa de pescado especial")

        resp_borrar = self.client.post(
            reverse("gestion:borrar_plato", args=[plato.pk])
        )
        self.assertRedirects(resp_borrar, reverse("gestion:panel_cocina"))
        self.assertFalse(Plato.objects.filter(pk=plato.pk).exists())
