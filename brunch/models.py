from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Categorie(models.Model):
    nume = models.CharField(
        max_length=60, unique=True,
        error_messages={"unique": "Există deja o categorie cu acest nume."},
    )
    descriere = models.TextField(null=True, blank=True)
    culoare = models.CharField(
        max_length=7, default="#E6EBD9",
        help_text="Culoare în format hexazecimal, de exemplu #E6EBD9.",
        error_messages={"max_length": "Culoarea poate avea cel mult 7 caractere."},
    )
    sigla = models.CharField(
        max_length=200, null=True, blank=True,
        help_text="Calea unei imagini din static sau numele unei pictograme.",
    )
    ordine_afisare = models.PositiveIntegerField(default=0, blank=True)

    class Meta:
        verbose_name = "categorie"
        verbose_name_plural = "categorii"
        ordering = ["ordine_afisare", "nume"]
        constraints = [
            models.CheckConstraint(check=models.Q(ordine_afisare__gte=0), name="categorie_ordine_pozitiva"),
            models.CheckConstraint(check=models.Q(culoare__regex=r"^#[0-9A-Fa-f]{6}$"), name="categorie_culoare_hex"),
        ]

    def __str__(self):
        return self.nume

    def get_absolute_url(self):
        return reverse("brunch:categorie", args=[self.nume])


class Furnizor(models.Model):
    nume = models.CharField(
        max_length=100, unique=True,
        error_messages={"unique": "Există deja un furnizor cu acest nume."},
    )
    telefon = models.CharField(max_length=20, null=True, blank=True)
    email = models.EmailField(
        null=True, blank=True,
        error_messages={"invalid": "Introdu o adresă de email validă pentru furnizor."},
    )

    class Meta:
        verbose_name = "furnizor"
        verbose_name_plural = "furnizori"
        ordering = ["nume"]

    def __str__(self):
        return self.nume


class Ingredient(models.Model):
    furnizor = models.ForeignKey(Furnizor, on_delete=models.PROTECT, related_name="ingrediente")
    nume = models.CharField(
        max_length=80, unique=True,
        error_messages={"unique": "Există deja un ingredient cu acest nume."},
    )
    alergen = models.BooleanField(default=False)
    denumiri_alternative = models.JSONField(
        default=list, blank=True,
        help_text='Listă de denumiri în format JSON, de exemplu ["lapte de vacă", "lapte integral"]. Pentru nicio denumire, folosește [].',
    )

    class Meta:
        verbose_name = "ingredient"
        verbose_name_plural = "ingrediente"
        ordering = ["nume"]

    def __str__(self):
        return self.nume


class Sediu(models.Model):
    nume = models.CharField(max_length=80)
    adresa = models.CharField(max_length=250)
    telefon = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        verbose_name = "sediu"
        verbose_name_plural = "sedii"
        ordering = ["nume"]

    def __str__(self):
        return f"{self.nume} - {self.adresa}"


class Preparat(models.Model):
    TIPURI = [("sarat", "Sărat"), ("dulce", "Dulce"), ("bautura", "Băutură")]

    categorie = models.ForeignKey(Categorie, on_delete=models.PROTECT, related_name="preparate")
    ingrediente = models.ManyToManyField(Ingredient, related_name="preparate")
    nume = models.CharField(
        max_length=100, unique=True,
        error_messages={"unique": "Există deja un preparat cu acest nume."},
    )
    descriere = models.TextField(null=True, blank=True)
    pret = models.DecimalField(
        max_digits=7, decimal_places=2,
        help_text="Prețul unei porții, în lei. Trebuie să fie mai mare decât zero.",
    )
    gramaj = models.PositiveIntegerField(help_text="Cantitatea unei porții: grame pentru mâncare, mililitri pentru băuturi.")
    calorii = models.PositiveIntegerField(help_text="Numărul de kilocalorii pentru întreaga porție.")
    vegetarian = models.BooleanField(default=False)
    disponibil = models.BooleanField(default=True)
    tip = models.CharField(max_length=10, choices=TIPURI, default="sarat")
    data_lansare = models.DateField(null=True, blank=True)
    data_adaugare = models.DateTimeField(default=timezone.now)
    stoc = models.PositiveIntegerField(default=0)
    taguri = ArrayField(models.CharField(max_length=32), default=list, blank=True)
    imagine = models.ImageField(upload_to="preparate/", null=True, blank=True)

    class Meta:
        verbose_name = "preparat"
        verbose_name_plural = "preparate"
        ordering = ["nume"]
        indexes = [
            models.Index(fields=["pret"], name="preparat_pret_idx"),
            models.Index(fields=["gramaj"], name="preparat_gramaj_idx"),
            models.Index(fields=["calorii"], name="preparat_calorii_idx"),
            models.Index(fields=["data_lansare"], name="preparat_lansare_idx"),
        ]
        constraints = [
            models.CheckConstraint(check=models.Q(pret__gt=0), name="preparat_pret_pozitiv"),
            models.CheckConstraint(check=models.Q(gramaj__gt=0), name="preparat_gramaj_pozitiv"),
            models.CheckConstraint(check=models.Q(calorii__gte=0), name="preparat_calorii_pozitive"),
            models.CheckConstraint(check=models.Q(tip__in=["sarat", "dulce", "bautura"]), name="preparat_tip_valid"),
        ]

    def __str__(self):
        return f"{self.nume} - {self.pret} lei"

    def get_absolute_url(self):
        return reverse("brunch:detaliu_produs", args=[self.pk])


class LotPreparat(models.Model):
    # Numarul lotului este unic pentru fiecare preparat.
    preparat = models.ForeignKey(Preparat, on_delete=models.CASCADE, related_name="loturi")
    numar_lot = models.PositiveIntegerField(help_text="Numărul lotului în cadrul preparatului ales.")
    sediu = models.ForeignKey(Sediu, on_delete=models.PROTECT, related_name="loturi")
    data_preparare = models.DateTimeField(default=timezone.now)
    data_expirare = models.DateTimeField(help_text="Trebuie să fie după data și ora preparării.")
    cantitate = models.PositiveIntegerField(help_text="Numărul de porții pregătite în acest lot.")

    class Meta:
        verbose_name = "lot de preparat"
        verbose_name_plural = "loturi de preparate"
        ordering = ["-data_preparare"]
        constraints = [
            # Un preparat nu poate avea doua loturi cu acelasi numar.
            models.UniqueConstraint(fields=["preparat", "numar_lot"], name="lot_preparat_numar_unic"),
            models.CheckConstraint(check=models.Q(numar_lot__gt=0), name="lot_numar_pozitiv"),
            models.CheckConstraint(check=models.Q(cantitate__gt=0), name="lot_cantitate_pozitiva"),
            models.CheckConstraint(check=models.Q(data_expirare__gt=models.F("data_preparare")), name="lot_expirare_dupa_preparare"),
        ]

    def __str__(self):
        return f"Lot {self.numar_lot} - {self.preparat.nume}"


class Departament(models.Model):
    nume = models.CharField(max_length=80, unique=True)
    cod = models.SlugField(unique=True)
    sef = models.ForeignKey("Angajat", on_delete=models.SET_NULL, null=True, blank=True,
                            related_name="departamente_conduse")

    def __str__(self):
        return self.nume


class TipMesaj(models.Model):
    cod = models.SlugField(unique=True)
    nume = models.CharField(max_length=40)
    minim_zile = models.PositiveSmallIntegerField()
    departamente = models.ManyToManyField(Departament)

    def __str__(self):
        return self.nume


class User(AbstractUser):
    id = models.AutoField(primary_key=True)
    telefon = models.CharField(max_length=15)
    oras = models.CharField(max_length=80)
    tara = models.CharField(max_length=80)
    cod = models.CharField(max_length=100, null=True, blank=True, unique=True)
    cod_generat_la = models.DateTimeField(null=True, blank=True)
    email_confirmat = models.BooleanField(default=False)
    reconfirmare_email = models.BooleanField(default=False)
    blocat = models.BooleanField(default=False)
    data_blocarii = models.DateTimeField(null=True, blank=True)
    suspendat_pana = models.DateTimeField(null=True, blank=True)
    cod_deblocare = models.CharField(max_length=64, null=True, blank=True, unique=True)
    notificare_profil = models.BooleanField(default=False)
    ultima_notificare_profil = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "auth_user"
        verbose_name = "utilizator"
        verbose_name_plural = "utilizatori"
        permissions = [
            ("vizualizeaza_oferta", "Poate vizualiza oferta"),
            ("administreaza_site", "Poate accesa informațiile și jurnalul site-ului"),
            ("citeste_mesaje", "Poate citi mesajele de contact"),
        ]


class Profil(models.Model):
    utilizator = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profil")
    adresa = models.CharField(max_length=200, blank=True)
    cod_postal = models.CharField(max_length=12, blank=True)


class Comanda(models.Model):
    utilizator = models.ForeignKey(User, on_delete=models.PROTECT)
    produse = models.ManyToManyField(Preparat, through="LinieComanda")
    data_inregistrarii = models.DateTimeField(default=timezone.now)
    data_ridicarii = models.DateTimeField()
    cheie_cumparare = models.UUIDField(null=True, unique=True, editable=False)
    destinatar_factura = models.EmailField(blank=True, editable=False)
    cale_factura = models.CharField(max_length=220, blank=True, editable=False)
    factura_trimisa = models.BooleanField(default=False, editable=False)
    adresa_site = models.URLField(max_length=350, blank=True, editable=False)
    status = models.CharField(max_length=12, choices=[
        ("noua", "Nouă"), ("pregatita", "Pregătită"), ("ridicata", "Ridicată"), ("anulata", "Anulată"),
    ], default="noua")


class LinieComanda(models.Model):
    comanda = models.ForeignKey(Comanda, on_delete=models.CASCADE)
    preparat = models.ForeignKey(Preparat, on_delete=models.PROTECT)
    cantitate = models.PositiveIntegerField()
    pret_unitar = models.DecimalField(max_digits=7, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["comanda", "preparat"], name="linie_comanda_preparat_unic"),
            models.CheckConstraint(check=models.Q(cantitate__gt=0), name="linie_cantitate_pozitiva"),
        ]


class Angajat(models.Model):
    utilizator = models.OneToOneField(User, on_delete=models.CASCADE, related_name="angajat")
    departament = models.ForeignKey(Departament, on_delete=models.PROTECT, related_name="angajati")
    functie = models.CharField(max_length=80)
    angajat_din = models.DateField()

    def __str__(self):
        return self.utilizator.get_full_name() or self.utilizator.username


class Evaluare(models.Model):
    utilizator = models.ForeignKey(User, on_delete=models.CASCADE)
    preparat = models.ForeignKey(Preparat, on_delete=models.CASCADE)
    stele = models.PositiveSmallIntegerField()
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(check=models.Q(stele__range=(1, 5)), name="evaluare_stele_valide"),
            models.UniqueConstraint(fields=["utilizator", "preparat"], name="evaluare_unica"),
        ]


class Recenzie(models.Model):
    utilizator = models.ForeignKey(User, on_delete=models.CASCADE)
    preparat = models.ForeignKey(Preparat, on_delete=models.CASCADE)
    text = models.TextField()
    data = models.DateTimeField(auto_now_add=True)


class Favorit(models.Model):
    utilizator = models.ForeignKey(User, on_delete=models.CASCADE)
    preparat = models.ForeignKey(Preparat, on_delete=models.CASCADE)
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["utilizator", "preparat"], name="favorit_unic"),
        ]


class Vizualizare(models.Model):
    utilizator = models.ForeignKey(User, on_delete=models.CASCADE)
    preparat = models.ForeignKey(Preparat, on_delete=models.CASCADE)
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data", "-pk"]
        indexes = [models.Index(fields=["utilizator", "-data"])]


class Promotie(models.Model):
    nume = models.CharField(max_length=100)
    data_creare = models.DateTimeField(auto_now_add=True)
    data_expirare = models.DateTimeField()
    subiect = models.CharField(max_length=120)
    mesaj = models.TextField()
    reducere = models.PositiveSmallIntegerField()
    categorii = models.ManyToManyField(Categorie)


class IncercareAutentificare(models.Model):
    username = models.CharField(max_length=150, db_index=True)
    ip = models.GenericIPAddressField(null=True)
    data = models.DateTimeField(auto_now_add=True, db_index=True)


class Accesare(models.Model):
    ip_client = models.CharField(max_length=45)
    url = models.URLField(max_length=2048)
    parametri = models.JSONField(default=dict, blank=True)
    comenzi_sql = models.JSONField(default=list, blank=True)
    data = models.DateTimeField(default=timezone.now, db_index=True)

    def lista_parametri(self):
        return [(nume, valoare if valoare != "" else None) for nume, valoare in self.parametri.items()]

    def string_url(self):
        return self.url

    def pagina(self):
        from urllib.parse import urlsplit
        return urlsplit(self.url).path or "/"

    def calculeaza_data(self, format="%A, %-d %B %Y", data=""):
        from django.utils.html import format_html
        from .views import formateaza_data
        moment = timezone.localtime(self.data)
        if data == "zi":
            text = formateaza_data(moment, "%-d %B %Y")
        elif data == "timp":
            text = formateaza_data(moment, "%H:%M:%S")
        else:
            text = formateaza_data(moment, format)
            if format == "%A, %-d %B %Y":
                text += " - " + formateaza_data(moment, "%H:%M:%S")
        return format_html('<section><h2>Data și ora</h2><p>{}</p></section>', text)


class ExecutieProgramata(models.Model):
    nume = models.CharField(max_length=60, unique=True)
    ultima_fereastra = models.CharField(max_length=40)


class Nota(Evaluare):
    # Folosim acelasi tabel si aceleasi restrictii pentru toate evaluarile.
    class Meta:
        proxy = True
        verbose_name = "notă"
        verbose_name_plural = "note"


class CerereFeedback(models.Model):
    utilizator = models.ForeignKey(User, on_delete=models.CASCADE)
    preparat = models.ForeignKey(Preparat, on_delete=models.CASCADE)
    origine = models.DateTimeField()
    urmatoarea = models.DateTimeField(db_index=True)
    luna = models.PositiveIntegerField(default=1)
    adresa_site = models.URLField(max_length=350)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["utilizator", "preparat"], name="feedback_utilizator_preparat"),
        ]
