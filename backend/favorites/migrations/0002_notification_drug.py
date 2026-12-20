import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0001_initial"),
        ("favorites", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="notification",
            name="drug",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="notifications",
                to="catalog.drug",
                verbose_name="Препарат",
            ),
        ),
    ]
