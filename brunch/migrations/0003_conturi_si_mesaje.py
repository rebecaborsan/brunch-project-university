# Generata de Django 4.2.5 la 2026-12-18 14:27.

from django.conf import settings
import django.contrib.auth.models
import django.contrib.auth.validators
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('brunch', '0002_catalog'),
    ]

    operations = [
        migrations.AddField(model_name="user", name="telefon", field=models.CharField(max_length=15, default=""), preserve_default=False),
        migrations.AddField(model_name="user", name="oras", field=models.CharField(max_length=80, default=""), preserve_default=False),
        migrations.AddField(model_name="user", name="tara", field=models.CharField(max_length=80, default=""), preserve_default=False),
        migrations.AddField(model_name="user", name="cod", field=models.CharField(blank=True, max_length=100, null=True, unique=True)),
        migrations.AddField(model_name="user", name="cod_generat_la", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="user", name="email_confirmat", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="user", name="blocat", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="user", name="data_blocarii", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="user", name="suspendat_pana", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="user", name="cod_deblocare", field=models.CharField(blank=True, max_length=64, null=True, unique=True)),
        migrations.AddField(model_name="user", name="notificare_profil", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="user", name="ultima_notificare_profil", field=models.DateTimeField(blank=True, null=True)),
        migrations.CreateModel(
            name='Accesare',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('ip_client', models.CharField(max_length=45)),
                ('url', models.URLField(max_length=2048)),
                ('parametri', models.JSONField(blank=True, default=dict)),
                ('data', models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
            ],
        ),
        migrations.CreateModel(
            name='Angajat',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('functie', models.CharField(max_length=80)),
                ('angajat_din', models.DateField()),
            ],
        ),
        migrations.CreateModel(
            name='Comanda',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data_inregistrarii', models.DateTimeField(default=django.utils.timezone.now)),
                ('data_ridicarii', models.DateTimeField()),
                ('status', models.CharField(choices=[('noua', 'Nouă'), ('pregatita', 'Pregătită'), ('ridicata', 'Ridicată'), ('anulata', 'Anulată')], default='noua', max_length=12)),
            ],
        ),
        migrations.CreateModel(
            name='Departament',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nume', models.CharField(max_length=80, unique=True)),
                ('cod', models.SlugField(unique=True)),
                ('sef', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='departamente_conduse', to='brunch.angajat')),
            ],
        ),
        migrations.CreateModel(
            name='IncercareAutentificare',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('username', models.CharField(db_index=True, max_length=150)),
                ('ip', models.GenericIPAddressField(null=True)),
                ('data', models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
        ),
        migrations.CreateModel(
            name='TipMesaj',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cod', models.SlugField(unique=True)),
                ('nume', models.CharField(max_length=40)),
                ('minim_zile', models.PositiveSmallIntegerField()),
                ('departamente', models.ManyToManyField(to='brunch.departament')),
            ],
        ),
        migrations.CreateModel(
            name='Recenzie',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.TextField()),
                ('data', models.DateTimeField(auto_now_add=True)),
                ('preparat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='brunch.preparat')),
                ('utilizator', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Promotie',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nume', models.CharField(max_length=100)),
                ('data_creare', models.DateTimeField(auto_now_add=True)),
                ('data_expirare', models.DateTimeField()),
                ('subiect', models.CharField(max_length=120)),
                ('mesaj', models.TextField()),
                ('reducere', models.PositiveSmallIntegerField()),
                ('categorii', models.ManyToManyField(to='brunch.categorie')),
            ],
        ),
        migrations.CreateModel(
            name='Profil',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('adresa', models.CharField(blank=True, max_length=200)),
                ('cod_postal', models.CharField(blank=True, max_length=12)),
                ('utilizator', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='profil', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='LinieComanda',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cantitate', models.PositiveIntegerField()),
                ('pret_unitar', models.DecimalField(decimal_places=2, max_digits=7)),
                ('comanda', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='brunch.comanda')),
                ('preparat', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='brunch.preparat')),
            ],
        ),
        migrations.CreateModel(
            name='Favorit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data', models.DateTimeField(auto_now_add=True)),
                ('preparat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='brunch.preparat')),
                ('utilizator', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Evaluare',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('stele', models.PositiveSmallIntegerField()),
                ('data', models.DateTimeField(auto_now_add=True)),
                ('preparat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='brunch.preparat')),
                ('utilizator', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddField(
            model_name='comanda',
            name='produse',
            field=models.ManyToManyField(through='brunch.LinieComanda', to='brunch.preparat'),
        ),
        migrations.AddField(
            model_name='comanda',
            name='utilizator',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='angajat',
            name='departament',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='angajati', to='brunch.departament'),
        ),
        migrations.AddField(
            model_name='angajat',
            name='utilizator',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='angajat', to=settings.AUTH_USER_MODEL),
        ),
        migrations.CreateModel(
            name='Vizualizare',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data', models.DateTimeField(auto_now_add=True)),
                ('preparat', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='brunch.preparat')),
                ('utilizator', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-data', '-pk'],
                'indexes': [models.Index(fields=['utilizator', '-data'], name='brunch_vizu_utiliza_7f7024_idx')],
            },
        ),
        migrations.AddConstraint(
            model_name='liniecomanda',
            constraint=models.UniqueConstraint(fields=('comanda', 'preparat'), name='linie_comanda_preparat_unic'),
        ),
        migrations.AddConstraint(
            model_name='liniecomanda',
            constraint=models.CheckConstraint(check=models.Q(('cantitate__gt', 0)), name='linie_cantitate_pozitiva'),
        ),
        migrations.AddConstraint(
            model_name='favorit',
            constraint=models.UniqueConstraint(fields=('utilizator', 'preparat'), name='favorit_unic'),
        ),
        migrations.AddConstraint(
            model_name='evaluare',
            constraint=models.CheckConstraint(check=models.Q(('stele__range', (1, 5))), name='evaluare_stele_valide'),
        ),
        migrations.AddConstraint(
            model_name='evaluare',
            constraint=models.UniqueConstraint(fields=('utilizator', 'preparat'), name='evaluare_unica'),
        ),
    ]
