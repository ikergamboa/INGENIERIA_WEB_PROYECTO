# Precio cerrado del menú del día. A los menús que ya existían se les pone 12,00 € (se puede editar).

from decimal import Decimal

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalogo", "0004_menudia"),
    ]

    operations = [
        migrations.AddField(
            model_name="menudia",
            name="precio",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("12.00"),
                max_digits=6,
                validators=[django.core.validators.MinValueValidator(Decimal("0.01"))],
                verbose_name="Precio del menú (€)",
            ),
            preserve_default=False,
        ),
    ]
