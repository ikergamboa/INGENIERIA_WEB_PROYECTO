import io
import shutil
import tempfile
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile

from django.test import TestCase, override_settings
from decimal import Decimal
from django.urls import reverse
from django.contrib.auth.models import User

from catalogo.models import Plato
from pedidos.models import Cliente

# Carpeta temporal para las imágenes subidas durante los tests:
# así no se guardan archivos de prueba en la carpeta media/ real del proyecto.
MEDIA_TEMPORAL = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class GestionTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        # Borramos la carpeta temporal con las imágenes de prueba al terminar.
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)
        super().tearDownClass()
    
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
        # Tras el login el cliente va a "Empieza" (calendario de menús)
        self.assertRedirects(resp_login, reverse("catalogo:empieza"))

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

    def test_cliente_no_puede_crear_plato(self):
        # Riesgo: que un usuario sin permisos de cocina (no staff) pueda modificar la carta.
        self.client.force_login(self.cliente_user)
        platos_antes = Plato.objects.count()

        respuesta = self.client.post(
            reverse("gestion:crear_plato"),
            {
                "nombre": "Plato no autorizado",
                "precio": "5.00",
                "categoria": "POSTRE",
                "calorias": 200,
                "num_disponible": 1,
                "imagen": self._crear_imagen_test("intruso.jpg"),
            },
        )

        # @staff_member_required lo manda al login del panel de administración
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("admin:login"), respuesta.url)
        self.assertEqual(Plato.objects.count(), platos_antes)

    def test_crear_plato_sin_imagen(self):
        # Riesgo: que se guarden platos sin foto (la imagen es obligatoria).
        self.client.force_login(self.staff_user)

        respuesta = self.client.post(
            reverse("gestion:crear_plato"),
            {
                "nombre": "Plato sin foto",
                "descripcion": "Falta la imagen",
                "precio": "6.00",
                "categoria": "PRIMERO",
                "calorias": 300,
                "num_disponible": 2,
            },
        )

        # No redirige: vuelve a mostrar el formulario con el error en el campo imagen
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("imagen", respuesta.context["form"].errors)
        self.assertFalse(Plato.objects.filter(nombre="Plato sin foto").exists())
