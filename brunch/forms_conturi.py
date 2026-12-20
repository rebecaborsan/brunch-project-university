from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .contact import telefon_valid
from .models import Profil, User


def nume_localitate(text):
    if not any(c.isalpha() for c in text) or not all(c.isalpha() or c in " -." for c in text):
        raise ValidationError("Folosește litere, spații, cratime sau puncte.")


def cod_postal_valid(text):
    if not text.isascii() or not text.isdigit() or len(text) != 6:
        raise ValidationError("Codul poștal trebuie să conțină șase cifre.")


class DateProfil(forms.ModelForm):
    telefon = forms.CharField(max_length=15, validators=[telefon_valid])
    oras = forms.CharField(label="Oraș", max_length=80, validators=[nume_localitate])
    tara = forms.CharField(label="Țară", max_length=80, validators=[nume_localitate])
    adresa = forms.CharField(label="Adresă", max_length=200, required=False)
    cod_postal = forms.CharField(label="Cod poștal", max_length=12, required=False, validators=[cod_postal_valid])
    email = forms.EmailField(label="E-mail")
    first_name = forms.CharField(label="Prenume", max_length=150)
    last_name = forms.CharField(label="Nume", max_length=150)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "telefon", "oras", "tara")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        profil = getattr(self.instance, "profil", None)
        if profil:
            for camp in ("adresa", "cod_postal"):
                self.initial[camp] = getattr(profil, camp)

    def save(self, commit=True):
        utilizator = super().save(commit=commit)
        if commit:
            self.salveaza_profil(utilizator)
        return utilizator

    def salveaza_profil(self, utilizator):
        valori = {camp: self.cleaned_data[camp] for camp in ("adresa", "cod_postal")}
        if any(valori.values()) or Profil.objects.filter(utilizator=utilizator).exists():
            profil, _ = Profil.objects.update_or_create(utilizator=utilizator, defaults=valori)
            utilizator.profil = profil


class Inregistrare(UserCreationForm, DateProfil):
    class Meta(DateProfil.Meta):
        fields = ("username", *DateProfil.Meta.fields, "adresa", "cod_postal", "password1", "password2")

    def clean_username(self):
        username = self.cleaned_data["username"]
        if username.casefold() == "admin":
            raise ValidationError("Acest nume de utilizator este rezervat.", code="rezervat")
        return super().clean_username()

    def save(self, commit=True):
        utilizator = super().save(commit=commit)
        if commit:
            self.salveaza_profil(utilizator)
        return utilizator


class Autentificare(forms.Form):
    username = forms.CharField(label="Nume de utilizator", max_length=150)
    password = forms.CharField(label="Parolă", strip=False, widget=forms.PasswordInput)
    retine = forms.BooleanField(label="Păstrează-mă conectat timp de o zi", required=False)
