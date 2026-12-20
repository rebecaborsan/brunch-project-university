from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms_catalog import AdaugarePreparat, FiltrePreparate
from .models import Categorie, Preparat
from .permisiuni import interzis
from .views import inregistreaza_accesare


def produse(request, nume=None):
    inregistreaza_accesare(request)
    categorie = get_object_or_404(Categorie, nume=nume) if nume else None
    lista = Preparat.objects.select_related("categorie")
    if categorie:
        lista = lista.filter(categorie=categorie)

    formular = FiltrePreparate(request.GET or None, categorie=categorie)
    date = {}
    if formular.is_bound:
        if formular.is_valid():
            date = formular.cleaned_data
            lista = formular.filtreaza(lista)
            if request.GET.get("filtre"):
                messages.success(request, "Filtrele au fost aplicate.")
        else:
            messages.error(request, "Verifică valorile din formularul de filtrare.")

    taguri = list(dict.fromkeys(tag for tag in request.GET.getlist("tag") if 0 < len(tag) <= 32))
    if taguri:
        lista = lista.filter(taguri__contains=taguri)

    coloana = request.GET.get("coloana", "nume")
    if coloana not in ("nume", "pret", "gramaj", "calorii", "stoc", "data_adaugare"):
        coloana = "nume"
    sens = request.GET.get("sort", "a")
    lista = lista.order_by(f"-{coloana}" if sens == "d" else coloana, "pk")
    pe_pagina = int(date.get("pe_pagina") or settings.PROD_PER_PAG)
    if request.GET.get("filtre") and request.session.get("produse_pe_pagina", settings.PROD_PER_PAG) != pe_pagina:
        messages.warning(request, "După schimbarea paginării poți sări peste unele produse sau le poți vedea din nou.")
    if not formular.errors:
        request.session["produse_pe_pagina"] = pe_pagina
    pagina = Paginator(lista, pe_pagina).get_page(request.GET.get("pagina"))
    if not pagina.paginator.count:
        messages.info(request, "Nu am găsit produse pentru selecția curentă.")
    if settings.DEBUG and request.GET.get("debug") == "1":
        if taguri:
            messages.debug(request, f"Taguri active: {len(taguri)}.")
        messages.debug(request, f"Catalogul este sortat după {coloana}.")

    parametri = request.GET.copy()
    parametri.pop("filtre", None)
    parametri.pop("pagina", None)
    cale = categorie.get_absolute_url() if categorie else reverse("brunch:produse")

    def link(**schimbari):
        query = parametri.copy()
        for cheie, valoare in schimbari.items():
            query.setlist(cheie, valoare if isinstance(valoare, list) else [valoare])
        sir = query.urlencode()
        return f"{cale}?{sir}" if sir else cale

    carduri = [
        (produs, [(tag, link(tag=list(dict.fromkeys([*taguri, tag])))) for tag in produs.taguri])
        for produs in pagina
    ]
    return render(request, "brunch/produse.html", {
        "categorie": categorie, "formular": formular, "carduri": carduri, "pagina": pagina,
        "activi": [(tag, link(tag=[t for t in taguri if t != tag])) for tag in taguri],
        "anterior": link(pagina=pagina.previous_page_number()) if pagina.has_previous() else "",
        "urmator": link(pagina=pagina.next_page_number()) if pagina.has_next() else "",
        "cale": cale, "coloane": date.get("coloane") or 3, "stoc_min": settings.STOC_MIN,
        "filtre_pastrate": [(k, v) for k in ("sort", "coloana", "tag") for v in request.GET.getlist(k)],
    })


def detaliu_produs(request, id):
    inregistreaza_accesare(request)
    produs = Preparat.objects.select_related("categorie").prefetch_related("ingrediente").filter(pk=id).first()
    if produs is None:
        return render(request, "brunch/produs_inexistent.html", status=404)
    if request.user.is_authenticated:
        from .conturi import memoreaza_vizualizare
        memoreaza_vizualizare(request.user, produs)
    similare = Preparat.objects.filter(categorie=produs.categorie).exclude(pk=id).order_by("?")[:settings.PRODUSE_SIMILARE]
    cale = reverse("brunch:produse")
    return render(request, "brunch/detaliu_produs.html", {
        "produs": produs, "stoc_min": settings.STOC_MIN, "similare": similare,
        "taguri": [(tag, f"{cale}?{urlencode({'tag': tag})}") for tag in produs.taguri],
    })


def adauga_produs(request):
    if not request.user.has_perm("brunch.add_preparat"):
        return interzis(request, "Eroare adaugare produse", "Nu ai voie să adaugi preparate.")
    formular = AdaugarePreparat(request.POST if request.method == "POST" else None, request.FILES or None)
    if request.method == "POST":
        if formular.is_valid():
            try:
                with transaction.atomic():
                    produs = formular.save(commit=False)
                    produs.pret = formular.pret_calculat()
                    produs.save()
                    formular.save_m2m()
            except IntegrityError:
                formular.add_error(None, "Preparatul nu a putut fi salvat. Verifică dacă denumirea este deja folosită.")
            else:
                messages.success(request, "Preparatul a fost adăugat în catalog.")
                return redirect(produs)
        messages.error(request, "Preparatul nu a fost salvat. Verifică formularul.")
    return render(request, "brunch/formular.html", {"formular": formular, "titlu": "Adaugă un preparat"})
