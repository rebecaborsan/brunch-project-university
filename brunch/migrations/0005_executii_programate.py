# Generata de Django 4.2.5 la 2026-12-18 15:05.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('brunch', '0004_date_initiale'),
    ]

    operations = [
        migrations.CreateModel(
            name='ExecutieProgramata',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nume', models.CharField(max_length=60, unique=True)),
                ('ultima_fereastra', models.CharField(max_length=40)),
            ],
        ),
    ]
