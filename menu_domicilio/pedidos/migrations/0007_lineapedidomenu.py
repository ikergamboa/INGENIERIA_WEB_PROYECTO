# Pedidos de menú con platos libres y cantidades (LineaPedidoMenu).
# Los pedidos que ya existían (primero/segundo/postre) se pasan a líneas antes de borrar esos campos.

import django.db.models.deletion
from django.db import migrations, models


def pasar_a_lineas(apps, schema_editor):
    PedidoMenu = apps.get_model('pedidos', 'PedidoMenu')
    LineaPedidoMenu = apps.get_model('pedidos', 'LineaPedidoMenu')
    for pedido in PedidoMenu.objects.all():
        for campo in ('primero_id', 'segundo_id', 'postre_id'):
            plato_id = getattr(pedido, campo)
            if plato_id:
                LineaPedidoMenu.objects.create(pedido=pedido, plato_id=plato_id, cantidad=1)


class Migration(migrations.Migration):

    dependencies = [
        ("catalogo", "0004_menudia"),
        ("pedidos", "0006_pedidomenu"),
    ]

    operations = [
        migrations.CreateModel(
            name="LineaPedidoMenu",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("cantidad", models.PositiveIntegerField(default=1, verbose_name="Cantidad")),
                (
                    "pedido",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="lineas",
                        to="pedidos.pedidomenu",
                    ),
                ),
                (
                    "plato",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="+",
                        to="catalogo.plato",
                    ),
                ),
            ],
            options={"ordering": ["pk"]},
        ),
        migrations.RunPython(pasar_a_lineas, migrations.RunPython.noop),
        migrations.RemoveField(model_name="pedidomenu", name="primero"),
        migrations.RemoveField(model_name="pedidomenu", name="segundo"),
        migrations.RemoveField(model_name="pedidomenu", name="postre"),
    ]
