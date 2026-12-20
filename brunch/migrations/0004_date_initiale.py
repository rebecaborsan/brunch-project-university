from django.db import migrations


def popula(apps, schema_editor):
    Categorie = apps.get_model("brunch", "Categorie")
    Departament = apps.get_model("brunch", "Departament")
    TipMesaj = apps.get_model("brunch", "TipMesaj")
    User = apps.get_model("brunch", "User")
    Preparat = apps.get_model("brunch", "Preparat")
    User.objects.filter(cod__isnull=True).update(email_confirmat=True)
    variante = [
        ("#DCE7CB", "🥑"), ("#FADECE", "🥞"), ("#E7DBEC", "☕"),
        ("#FAE9AC", "🍳"), ("#D6E8E7", "🍓"),
    ]
    for index, categorie in enumerate(Categorie.objects.all()):
        culoare, sigla = variante[index % len(variante)]
        if not categorie.sigla:
            categorie.culoare, categorie.sigla = culoare, sigla
            categorie.save(update_fields=["culoare", "sigla"])
    Categorie.objects.get_or_create(nume="Specialități viitoare", defaults={
        "culoare": "#E2E8CF", "sigla": "🌱", "descriere": "Selecția viitoare a localului.",
    })
    for preparat in Preparat.objects.prefetch_related("ingrediente"):
        preparat.taguri = [preparat.tip]
        if preparat.vegetarian:
            preparat.taguri.append("vegetarian")
        preparat.stoc = preparat.loturi.order_by("-data_preparare").values_list("cantitate", flat=True).first() or 0
        preparat.save(update_fields=["taguri", "stoc"])
    departamente = {}
    for cod, nume in {
        "clienti": "Relații cu clienții", "calitate": "Calitate", "administratie": "Administrație",
        "comenzi": "Comenzi", "rezervari": "Rezervări",
    }.items():
        departamente[cod], _ = Departament.objects.get_or_create(cod=cod, defaults={"nume": nume})
    for cod, nume, zile, destinatii in [
        ("reclamatie", "Reclamație", 2, ["calitate", "clienti"]),
        ("intrebare", "Întrebare", 2, ["clienti", "comenzi"]),
        ("review", "Review", 4, ["calitate", "administratie"]),
        ("cerere", "Cerere", 4, ["comenzi", "administratie", "clienti"]),
        ("programare", "Programare", 2, ["rezervari", "clienti"]),
    ]:
        tip, _ = TipMesaj.objects.get_or_create(cod=cod, defaults={"nume": nume, "minim_zile": zile})
        tip.departamente.set(departamente[destinatie] for destinatie in destinatii)


class Migration(migrations.Migration):
    dependencies = [("brunch", "0003_conturi_si_mesaje")]
    operations = [migrations.RunPython(popula, migrations.RunPython.noop)]
