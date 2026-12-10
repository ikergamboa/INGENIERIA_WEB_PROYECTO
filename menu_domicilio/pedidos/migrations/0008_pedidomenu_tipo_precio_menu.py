# Tipo de pedido (menú del día o carta) y precio del menú pagado.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("pedidos", "0007_lineapedidomenu"),
    ]

    operations = [
        migrations.AddField(
            model_name="pedidomenu",
            name="tipo",
            field=models.CharField(
                choices=[("MENU", "Menú del día"), ("CARTA", "Carta")],
                default="MENU",
                max_length=10,
                verbose_name="Tipo de pedido",
            ),
        ),
        migrations.AddField(
            model_name="pedidomenu",
            name="precio_menu",
            field=models.DecimalField(
                blank=True, decimal_places=2, max_digits=6, null=True, verbose_name="Precio del menú (€)"
            ),
        ),
    ]
