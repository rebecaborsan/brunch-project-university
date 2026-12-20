from decimal import Decimal, ROUND_HALF_UP

from django import forms
from django.core.exceptions import ValidationError

from .models import Categorie, Ingredient, Preparat


BOOLEAN = [("", "Oricare"), ("da", "Da"), ("nu", "Nu")]
DATA = {"type": "date"}


class FiltrePreparate(forms.Form):
    id = forms.IntegerField(label="ID", min_value=1, required=False, error_messages={
        "invalid": "ID-ul trebuie să fie un număr întreg.", "min_value": "ID-ul trebuie să fie pozitiv.",
    })
    nume = forms.CharField(max_length=100, required=False, error_messages={
        "max_length": "Numele poate avea maximum 100 de caractere.",
    })
    descriere = forms.CharField(required=False)
    categorie = forms.ModelChoiceField(queryset=Categorie.objects.all(), required=False, error_messages={
        "invalid_choice": "Categoria selectată nu există.",
    })
    ingrediente = forms.ModelChoiceField(label="Ingredient", queryset=Ingredient.objects.all(), required=False)
    pret_min = forms.DecimalField(label="Preț minim", min_value=0, required=False, error_messages={
        "min_value": "Prețul minim nu poate fi negativ.", "invalid": "Scrie un număr pentru prețul minim.",
    })
    pret_max = forms.DecimalField(label="Preț maxim", min_value=0, required=False, error_messages={
        "min_value": "Prețul maxim nu poate fi negativ.", "invalid": "Scrie un număr pentru prețul maxim.",
    })
    gramaj = forms.IntegerField(min_value=1, required=False, error_messages={
        "min_value": "Gramajul trebuie să fie pozitiv.", "invalid": "Gramajul trebuie să fie un număr întreg.",
    })
    calorii = forms.IntegerField(min_value=0, required=False)
    vegetarian = forms.ChoiceField(choices=BOOLEAN, required=False)
    disponibil = forms.ChoiceField(choices=BOOLEAN, required=False)
    tip = forms.ChoiceField(choices=[("", "Oricare"), *Preparat.TIPURI], required=False)
    data_lansare = forms.DateField(required=False, widget=forms.DateInput(attrs=DATA))
    data_adaugare = forms.DateField(required=False, widget=forms.DateInput(attrs=DATA))
    imagine = forms.ChoiceField(label="Are imagine", choices=BOOLEAN, required=False)
    stoc = forms.IntegerField(min_value=0, required=False)
    taguri = forms.CharField(max_length=32, label="Cuvânt-cheie", required=False)
    pe_pagina = forms.ChoiceField(label="Produse pe pagină", choices=[(n, n) for n in (6, 12, 18, 24)], required=False)
    coloane = forms.ChoiceField(choices=[(n, n) for n in (1, 2, 3)], required=False)

    def __init__(self, *args, categorie=None, **kwargs):
        self.categorie = categorie
        super().__init__(*args, **kwargs)
        self.initial.update(pe_pagina=6, coloane=3)
        if categorie:
            self.initial["categorie"] = categorie.pk
            self.fields["categorie"].widget = forms.HiddenInput(attrs={"readonly": True})

    def clean_categorie(self):
        valoare = self.cleaned_data["categorie"]
        if self.categorie and "categorie" in self.data and valoare != self.categorie:
            raise ValidationError("Categoria paginii nu poate fi modificată din formular.")
        return self.categorie or valoare

    def clean(self):
        date = super().clean()
        minim, maxim = date.get("pret_min"), date.get("pret_max")
        if minim is not None and maxim is not None and minim > maxim:
            self.add_error("pret_max", "Prețul maxim trebuie să fie cel puțin egal cu cel minim.")
        return date

    def filtreaza(self, lista):
        filtre = {
            "id": "pk", "nume": "nume__icontains", "descriere": "descriere__icontains",
            "categorie": "categorie", "ingrediente": "ingrediente", "pret_min": "pret__gte",
            "pret_max": "pret__lte", "gramaj": "gramaj", "calorii": "calorii", "tip": "tip",
            "data_lansare": "data_lansare", "data_adaugare": "data_adaugare__date", "stoc": "stoc",
        }
        for camp, cautare in filtre.items():
            valoare = self.cleaned_data.get(camp)
            if valoare is not None and valoare != "":
                lista = lista.filter(**{cautare: valoare})
        for camp in ("vegetarian", "disponibil"):
            if self.cleaned_data[camp]:
                lista = lista.filter(**{camp: self.cleaned_data[camp] == "da"})
        if self.cleaned_data["taguri"]:
            lista = lista.filter(taguri__contains=[self.cleaned_data["taguri"]])
        if self.cleaned_data["imagine"]:
            from django.db.models import Q
            fara_imagine = Q(imagine="") | Q(imagine__isnull=True)
            lista = lista.filter(fara_imagine if self.cleaned_data["imagine"] == "nu" else ~fara_imagine)
        return lista


def verifica_litere(text):
    if not any(litera.isalpha() for litera in text):
        raise ValidationError("Textul trebuie să conțină cel puțin o literă.")


def verifica_lungime_nume(text):
    if len(text.strip()) < 3:
        raise ValidationError("Denumirea trebuie să aibă minimum trei caractere.")


class AdaugarePreparat(forms.ModelForm):
    nume = forms.CharField(label="Denumire în meniu", max_length=100,
                           validators=[verifica_litere, verifica_lungime_nume],
                           help_text="Numele pe care îl vor vedea clienții.",
                           error_messages={"required": "Scrie denumirea preparatului.", "max_length": "Denumirea este prea lungă."})
    descriere = forms.CharField(label="Descriere pentru clienți", required=False,
                               widget=forms.Textarea, validators=[verifica_litere])
    cost = forms.DecimalField(label="Costul unei porții", max_digits=7, decimal_places=2,
                              help_text="Costul în lei înainte de adaos.",
                              error_messages={"invalid": "Introdu costul în lei.", "required": "Costul este obligatoriu."})
    adaos = forms.DecimalField(label="Adaos (%)", max_digits=5, decimal_places=2,
                               error_messages={"invalid": "Introdu adaosul procentual.", "required": "Adaosul este obligatoriu."})

    class Meta:
        model = Preparat
        fields = ("nume", "descriere", "categorie", "ingrediente", "gramaj", "calorii",
                  "vegetarian", "disponibil", "tip", "stoc", "taguri", "imagine")

    def clean_cost(self):
        if self.cleaned_data["cost"] <= 0:
            raise ValidationError("Costul trebuie să fie mai mare decât zero.")
        return self.cleaned_data["cost"]

    def clean_adaos(self):
        if not 0 <= self.cleaned_data["adaos"] <= 200:
            raise ValidationError("Adaosul trebuie să fie între 0 și 200%.")
        return self.cleaned_data["adaos"]

    def clean_gramaj(self):
        if self.cleaned_data["gramaj"] <= 0:
            raise ValidationError("Porția trebuie să aibă un gramaj pozitiv.")
        return self.cleaned_data["gramaj"]

    def pret_calculat(self):
        return (self.cleaned_data["cost"] * (1 + self.cleaned_data["adaos"] / 100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def clean(self):
        date = super().clean()
        if "cost" in date and "adaos" in date and self.pret_calculat() > Decimal("99999.99"):
            self.add_error("adaos", "Costul și adaosul dau un preț prea mare pentru catalog.")
        return date
