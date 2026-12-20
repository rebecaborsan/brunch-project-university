# Generata de Django 4.2.5 la 2026-12-18 14:27.

import django.contrib.postgres.fields
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('brunch', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='preparat',
            name='stoc',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='preparat',
            name='taguri',
            field=django.contrib.postgres.fields.ArrayField(base_field=models.CharField(max_length=32), blank=True, default=list, size=None),
        ),
    ]
