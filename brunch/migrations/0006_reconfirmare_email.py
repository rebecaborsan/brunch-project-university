# Generata de Django 4.2.5 la 2026-12-18 15:14.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('brunch', '0005_executii_programate'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='reconfirmare_email',
            field=models.BooleanField(default=False),
        ),
    ]
