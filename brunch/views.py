import logging

from django.shortcuts import render
from django.http import Http404
from django.utils import timezone

from .models import Accesare
from .permisiuni import interzis

logger = logging.getLogger("brunch")


DESCRIERE = (
    "Brunch & Bloom este un site comercial dedicat unui local de brunch, care va "
    "oferi spre vânzare preparate pentru late breakfast, precum ouă Benedict, "
    "toasturi cu avocado, clătite și boluri cu iaurt și fructe, alături de cafea, "
    "ceai și sucuri naturale. Platforma va permite consultarea meniului și "
    "filtrarea produselor după categorie, preț și opțiuni vegetariene. Fiecare "
    "preparat va avea o descriere, ingrediente, alergeni, gramaj și preț. "
    "Utilizatorii își vor putea crea un cont, adăuga produse în coș, plasa "
    "comenzi pentru ridicare din local și adăuga recenzii produselor cumpărate. "
    "Administratorul va putea gestiona produsele, categoriile, prețurile, "
    "disponibilitatea preparatelor și comenzile."
)
ZILE = ("Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică")
LUNI = (
    "Ianuarie", "Februarie", "Martie", "Aprilie", "Mai", "Iunie",
    "Iulie", "August", "Septembrie", "Octombrie", "Noiembrie", "Decembrie",
)
FORMAT_DATA = "%A, %-d %B %Y"


def formateaza_data(data, format=FORMAT_DATA):
    traduceri = {
        "%A": ZILE[data.weekday()],
        "%a": ZILE[data.weekday()][:3],
        "%B": LUNI[data.month - 1],
        "%b": LUNI[data.month - 1][:3],
        "%-d": str(data.day),
    }
    rezultat = []
    # %% reprezinta semnul procent, nu un cod de data.
    for fragment in format.split("%%"):
        for cod, text in traduceri.items():
            fragment = fragment.replace(cod, text)
        rezultat.append(data.strftime(fragment))
    return "%".join(rezultat)


def inregistreaza_accesare(request):
    parametri = {}
    for nume in request.GET:
        valori = request.GET.getlist(nume)
        parametri[nume] = valori if len(valori) > 1 else valori[0]
    accesare = Accesare.objects.create(
        ip_client=request.ip_client, url=request.build_absolute_uri(), parametri=parametri,
    )
    logger.debug("Accesare salvata pentru pagina %s.", accesare.pagina())
    return accesare


def index(request):
    inregistreaza_accesare(request)
    return render(request, "brunch/index.html", {"descriere": DESCRIERE})


def info(request):
    if not request.user.has_perm("brunch.administreaza_site"):
        return interzis(request, mesaj="Nu ai voie să vezi informațiile despre server.")
    accesare = inregistreaza_accesare(request)
    mod = request.GET.get("data", "")
    return render(request, "brunch/info.html", {
        "sectiune_data": accesare.calculeaza_data(data=mod),
        "mod": mod,
    })


PAGINI = {
    "/": "Pagina principală", "/info": "Informații despre server",
    "/log": "Jurnalul accesărilor", "/despre": "Despre noi", "/istoric": "Istoric",
    "/produse": "Produse", "/contact": "Contact", "/cos_virtual": "Coș virtual",
    "/meniu_sezon": "Meniu de sezon", "/evenimente": "Evenimente",
}
CAMPURI = ["id", "ip_client", "url", "parametri", "data"]


def log(request):
    if not request.user.has_perm("brunch.administreaza_site"):
        return interzis(request, mesaj="Nu ai voie să vezi jurnalul accesărilor.")
    inregistreaza_accesare(request)
    accesari = list(Accesare.objects.order_by("pk"))
    selectate = list(accesari)
    erori = []

    if "iduri" in request.GET:
        selectate = []
        iduri_afisate = set()
        dupa_id = {accesare.id: accesare for accesare in accesari}
        for grup in request.GET.getlist("iduri"):
            for valoare in grup.split(","):
                try:
                    id_accesare = int(valoare.strip())
                except ValueError:
                    erori.append("ID invalid: " + valoare)
                    continue
                if id_accesare not in dupa_id:
                    erori.append(f"Nu există accesarea cu ID-ul {id_accesare}.")
                elif request.GET.get("dubluri", "false") == "true" or id_accesare not in iduri_afisate:
                    selectate.append(dupa_id[id_accesare])
                    iduri_afisate.add(id_accesare)

    if "ultimele" in request.GET:
        try:
            n = int(request.GET["ultimele"])
            if n < 0:
                raise ValueError
        except ValueError:
            erori.append("Parametrul ultimele trebuie să fie un număr întreg nenegativ.")
            selectate = []
        else:
            k = len(accesari)
            if n > k:
                erori.append(f"Exista doar {k} accesari fata de {n} accesari cerute")
            # Pastram ordinea din iduri.
            ultimele_iduri = {a.id for a in accesari[-n:]} if n else set()
            selectate = [a for a in selectate if a.id in ultimele_iduri]

    coloane = []
    if "tabel" in request.GET:
        valoare = request.GET["tabel"]
        cerute = CAMPURI if valoare == "tot" else valoare.split(",")
        for nume in cerute:
            nume = nume.strip()
            if nume not in CAMPURI:
                erori.append("Proprietate necunoscută: " + nume)
            elif nume not in coloane:
                coloane.append(nume)

    randuri = []
    for accesare in selectate:
        valori = []
        for camp in coloane:
            valoare = getattr(accesare, camp)
            if camp == "data":
                valoare = formateaza_data(timezone.localtime(valoare), "%A, %-d %B %Y %H:%M:%S")
            valori.append(valoare)
        randuri.append({"id": accesare.id, "valori": valori})

    # Includem si paginile cu zero accesari.
    numarari = {cale: 0 for cale in PAGINI}
    for accesare in accesari:
        cale = accesare.pagina()
        numarari[cale] = numarari.get(cale, 0) + 1
    minim, maxim = min(numarari.values()), max(numarari.values())
    putine = [PAGINI.get(cale, cale) for cale, nr in numarari.items() if nr == minim]
    multe = [PAGINI.get(cale, cale) for cale, nr in numarari.items() if nr == maxim]
    detalii = [{"id": a.id, "moment": formateaza_data(timezone.localtime(a.data), "%A, %-d %B %Y %H:%M:%S")}
               for a in selectate]
    return render(request, "brunch/log.html", {
        "accesari": selectate, "erori": erori, "coloane": coloane, "randuri": randuri,
        "mod": request.GET.get("accesari", ""), "detalii": detalii,
        "total": len(accesari), "parametri": list(request.GET),
        "nr_parametri": sum(len(request.GET.getlist(nume)) for nume in request.GET),
        "putine": putine, "multe": multe, "minim": minim, "maxim": maxim,
    })


def detaliu_accesare(request, id):
    inregistreaza_accesare(request)
    if not request.user.has_perm("brunch.administreaza_site"):
        return interzis(request, mesaj="Nu ai voie să vezi detaliile accesărilor.")
    accesare = Accesare.objects.filter(pk=id).first()
    if not accesare:
        raise Http404("Accesarea cerută nu există.")
    return render(request, "brunch/accesare.html", {"accesare": accesare})


def despre(request):
    inregistreaza_accesare(request)
    return render(request, "brunch/despre.html")


def istoric(request):
    inregistreaza_accesare(request)
    return render(request, "brunch/istoric.html")


def in_lucru(request):
    inregistreaza_accesare(request)
    return render(request, "brunch/in_lucru.html")
