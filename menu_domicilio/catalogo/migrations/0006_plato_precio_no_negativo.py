# El precio de un plato no puede ser negativo (solo cambia la validación, no la tabla)

from decimal import Decimal

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalogo", "0005_menudia_precio"),
    ]

    operations = [
        migrations.AlterField(
            model_name="plato",
            name="precio",
            field=models.DecimalField(
                decimal_places=2,
                max_digits=6,
                validators=[django.core.validators.MinValueValidator(Decimal("0"), message="El precio no puede ser negativo.")],
                verbose_name="Precio (€)",
            ),
        ),
    ]
