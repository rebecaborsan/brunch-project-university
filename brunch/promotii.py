from datetime import timedelta
import logging

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mass_mail
from django.db import transaction
from django.db.models import Count
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Categorie, Promotie, Vizualizare
from .permisiuni import interzis


logger = logging.getLogger("brunch")
TEMPLATE_PROMOTII = {
    "sarat": "brunch/email/promotie_sarata.txt",
    "dulce": "brunch/email/promotie_dulce.txt",
    "bautura": "brunch/email/promotie_bauturi.txt",
}


def sabloane_categorii():
    sabloane = {}
    for categorie in Categorie.objects.filter(preparate__isnull=False).distinct():
        tip = categorie.preparate.values("tip").annotate(numar=Count("pk")).order_by("-numar", "tip").first()
        sabloane[categorie.pk] = TEMPLATE_PROMOTII[tip["tip"]]
    return sabloane


class FormularPromotie(forms.ModelForm):
    zile = forms.IntegerField(label="Durata promoției în zile", min_value=1, max_value=90)
    reducere = forms.IntegerField(label="Reducere (%)", min_value=1, max_value=100)
    categorii = forms.ModelMultipleChoiceField(queryset=Categorie.objects.none(), widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Promotie
        fields = ("nume", "subiect", "mesaj", "zile", "reducere", "categorii")

    def __init__(self, *args, categorii, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categorii"].queryset = Categorie.objects.filter(pk__in=categorii)
        self.initial["categorii"] = categorii


def promotii(request):
    if not request.user.has_perm("brunch.administreaza_site"):
        return interzis(request, mesaj="Nu ai voie să creezi promoții.")
    sabloane = sabloane_categorii()
    formular = FormularPromotie(request.POST if request.method == "POST" else None, categorii=list(sabloane))
    if formular.is_valid():
        with transaction.atomic():
            promotie = formular.save(commit=False)
            promotie.data_expirare = timezone.now() + timedelta(days=formular.cleaned_data["zile"])
            promotie.save()
            formular.save_m2m()
        pachet = []
        for categorie in promotie.categorii.all():
            destinatari = Vizualizare.objects.filter(
                preparat__categorie=categorie, utilizator__email_confirmat=True, utilizator__is_active=True,
                utilizator__blocat=False,
            ).exclude(utilizator__email="").order_by().values(
                "utilizator_id", "utilizator__email",
            ).annotate(numar=Count("pk")).filter(numar__gte=settings.MIN_VIZUALIZARI_PROMOTIE)
            text = render_to_string(sabloane[categorie.pk], {"promotie": promotie, "categorie": categorie})
            adrese = {destinatar["utilizator__email"] for destinatar in destinatari}
            pachet.extend((promotie.subiect, text, settings.DEFAULT_FROM_EMAIL, [adresa]) for adresa in sorted(adrese))
        try:
            trimise = send_mass_mail(pachet) if pachet else 0
        except Exception:
            logger.critical("E-mailurile pentru promotia %s nu au fost trimise.", promotie.pk, exc_info=True)
            messages.error(request, "Promoția a fost salvată, dar livrarea e-mailurilor a întâmpinat o eroare.")
        else:
            messages.success(request, f"Promoția a fost salvată. E-mailuri trimise: {trimise}.")
        return redirect("brunch:promotii")
    return render(request, "brunch/formular.html", {"formular": formular, "titlu": "Promoții", "buton": "Salvează și trimite"})
