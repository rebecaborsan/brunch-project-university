import os
import json
import logging
import re
import secrets
from datetime import date
from pathlib import Path

from django import forms
from django.contrib import messages
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.html import escape

from .models import Departament, TipMesaj


logger = logging.getLogger("brunch")
TELEFON = re.compile(r"(?:\+40|0)7[0-9]{8}\Z")
CUVINTE = re.compile(r"[^\W_]+", re.UNICODE)
LINK = re.compile(r"https?://|[^\W_]+(?:\.[^\W_]+){2}", re.IGNORECASE)
RADACINA = Path(__file__).parent / "Mesaje_nerezolvate"


def varsta(nastere):
    azi = timezone.localdate()
    luni = (azi.year - nastere.year) * 12 + azi.month - nastere.month - (azi.day < nastere.day)
    return divmod(luni, 12)


def telefon_valid(text):
    if not TELEFON.fullmatch(text):
        raise ValidationError("Folosește un număr mobil românesc, de forma 07xxxxxxxx sau +407xxxxxxxx.")


def text_fara_link(text):
    if LINK.search(text):
        raise ValidationError("Textul nu poate conține adrese web.")


def inceput_cu_majuscula(text):
    if not text[0].isupper() or not all(c.isalpha() or c in " -" for c in text):
        raise ValidationError("Începe cu literă mare și folosește doar litere, spații și cratime.")


def majuscule_nume(text):
    if any(not fragment[0].isupper() for fragment in re.split(r"[ -]+", text) if fragment):
        raise ValidationError("Scrie fiecare nume cu inițială mare.")


def data_din_cnp(cnp):
    if not re.fullmatch(r"[1256][0-9]{12}", cnp):
        raise ValidationError("CNP-ul trebuie să aibă 13 cifre și să înceapă cu 1, 2, 5 sau 6.")
    try:
        an = 1900 if cnp[0] in "12" else 2000
        return date(an + int(cnp[1:3]), int(cnp[3:5]), int(cnp[5:7]))
    except ValueError as eroare:
        raise ValidationError("CNP-ul nu conține o dată calendaristică validă.") from eroare


class FormularContact(forms.Form):
    nume = forms.CharField(max_length=10, validators=[inceput_cu_majuscula, majuscule_nume])
    prenume = forms.CharField(max_length=30, required=False, validators=[inceput_cu_majuscula, majuscule_nume],
                              help_text="Poți separa prenumele prin spațiu sau cratimă.")
    cnp = forms.CharField(label="CNP", max_length=13, required=False, widget=forms.TextInput(attrs={"inputmode": "numeric"}))
    data_nasterii = forms.DateField(label="Data nașterii", widget=forms.DateInput(attrs={"type": "date"}),
                                   error_messages={"invalid": "Alege o dată de naștere validă."})
    email = forms.EmailField(label="E-mail", error_messages={"invalid": "Introdu o adresă de e-mail validă."})
    confirmare_email = forms.EmailField(label="Confirmare e-mail")
    telefon = forms.CharField(required=False, validators=[telefon_valid], help_text="Format 07xxxxxxxx sau +407xxxxxxxx.")
    tip = forms.ModelChoiceField(label="Tip mesaj", queryset=TipMesaj.objects.all(), empty_label="Neselectat",
                                 error_messages={"required": "Alege tipul mesajului.", "invalid_choice": "Tipul de mesaj nu există."})
    departament = forms.ModelChoiceField(label="Departament destinație", queryset=Departament.objects.all(),
                                         empty_label="Neselectat", error_messages={
                                             "required": "Alege departamentul.", "invalid_choice": "Departamentul nu există.",
                                         })
    subiect = forms.CharField(max_length=100, validators=[text_fara_link, inceput_cu_majuscula])
    zile = forms.IntegerField(label="Minim zile de așteptare", min_value=1, max_value=30,
                              help_text="Review-uri și cereri: minimum 4 zile. Întrebări, reclamații și programări: minimum 2. Maximul este 30.",
                              error_messages={"min_value": "Introdu cel puțin o zi.", "max_value": "Maximul este 30 de zile."})
    mesaj = forms.CharField(label="Mesaj (semnează la final cu numele tău)", widget=forms.Textarea,
                            max_length=2000, validators=[text_fara_link])
    imagine_1 = forms.ImageField(label="Imaginea 1", required=False)
    imagine_2 = forms.ImageField(label="Imaginea 2", required=False)
    imagine_3 = forms.ImageField(label="Imaginea 3", required=False)
    acord = forms.BooleanField(label="Sunt de acord cu prelucrarea datelor", error_messages={
        "required": "Bifează acordul pentru prelucrarea datelor.",
    })
    cod = forms.CharField(widget=forms.HiddenInput, error_messages={"required": "Reîncarcă pagina pentru un cod de cerere."})

    def clean_cnp(self):
        cnp = self.cleaned_data["cnp"]
        if cnp:
            self.data_cnp = data_din_cnp(cnp)
        return cnp

    def clean_data_nasterii(self):
        nastere = self.cleaned_data["data_nasterii"]
        if varsta(nastere)[0] < 18:
            raise ValidationError("Trebuie să ai cel puțin 18 ani pentru a trimite mesajul.")
        return nastere

    def clean_mesaj(self):
        text = self.cleaned_data["mesaj"]
        cuvinte = CUVINTE.findall(text)
        if not 5 <= len(cuvinte) <= 100:
            raise ValidationError("Mesajul trebuie să conțină între 5 și 100 de cuvinte.")
        if any(len(cuvant) > 15 for cuvant in cuvinte):
            raise ValidationError("Un cuvânt din mesaj poate avea maximum 15 caractere.")
        return text

    def clean_email(self):
        email = self.cleaned_data["email"]
        if email.rsplit("@", 1)[1].lower() in {"guerillamail.com", "yopmail.com"}:
            raise ValidationError("Introdu o adresă de e-mail permanentă.")
        return email

    def clean_cod(self):
        cod = self.cleaned_data["cod"]
        try:
            signing.loads(cod, salt="brunch.contact", max_age=3600)
        except signing.BadSignature as eroare:
            raise ValidationError("Codul cererii a expirat sau a fost modificat. Reîncarcă pagina.") from eroare
        return cod

    def clean(self):
        date_formular = super().clean()
        email = date_formular.get("email")
        if email and date_formular.get("confirmare_email") and email != date_formular["confirmare_email"]:
            self.add_error("confirmare_email", "Adresele de e-mail trebuie să coincidă.")
        mesaj, nume = date_formular.get("mesaj"), date_formular.get("nume")
        if mesaj and nume and CUVINTE.findall(mesaj)[-1].casefold() != CUVINTE.findall(nume)[-1].casefold():
            self.add_error("mesaj", "Semnează mesajul la final cu numele tău.")
        nastere = date_formular.get("data_nasterii")
        if nastere and getattr(self, "data_cnp", nastere) != nastere:
            self.add_error("cnp", "Data din CNP diferă de data nașterii.")
        tip, departament = date_formular.get("tip"), date_formular.get("departament")
        if tip:
            zile = date_formular.get("zile")
            if zile is not None and zile < tip.minim_zile:
                self.add_error("zile", f"Pentru acest tip de mesaj sunt necesare minimum {tip.minim_zile} zile.")
            if departament and not tip.departamente.filter(pk=departament.pk).exists():
                self.add_error("departament", "Departamentul nu primește mesaje de acest tip.")
        for i in range(1, 4):
            imagine = date_formular.get(f"imagine_{i}")
            if imagine and (imagine.size > 5 * 1024 * 1024 or imagine.image.format not in {"JPEG", "PNG", "WEBP", "GIF"}):
                self.add_error(f"imagine_{i}", "Alege un fișier JPEG, PNG, GIF sau WebP de cel mult 5 MB.")
            elif imagine and i > 1 and not date_formular.get(f"imagine_{i - 1}"):
                self.add_error(f"imagine_{i}", "Încarcă mai întâi imaginea anterioară.")
        return date_formular


def salveaza_mesaj(request, date_formular):
    moment = timezone.now()
    ani, luni = varsta(date_formular["data_nasterii"])
    urgent = date_formular["zile"] == date_formular["tip"].minim_zile
    folder = RADACINA / date_formular["departament"].cod
    try:
        folder.mkdir(parents=True, mode=0o700)
    except FileExistsError:
        pass
    stampila = f"{moment.timestamp():.6f}"
    nume_fisier = f"mesaj_{stampila}{'_urgent' if urgent else ''}.json"
    date_json = {k: v for k, v in date_formular.items() if not k.startswith("imagine_") and
                 k not in {"confirmare_email", "data_nasterii", "tip", "departament", "mesaj"}}
    text = re.sub(r"(^|[.!?]+\s+)([^\W\d_])", lambda m: m[1] + m[2].upper(), date_formular["mesaj"], flags=re.MULTILINE)
    date_json.update(varsta=f"{ani} ani și {luni} luni", tip=date_formular["tip"].cod,
                     departament=date_formular["departament"].cod, urgent=urgent,
                     mesaj="".join(f"<p>{escape(' '.join(linie.split()))}</p>" for linie in text.splitlines() if linie.strip()),
                     ip=request.ip_client, primit_la=timezone.localtime(moment).isoformat())
    stocare = FileSystemStorage(location=folder, file_permissions_mode=0o600)
    salvate = []
    cale = folder / nume_fisier
    temporar = folder / (nume_fisier + ".tmp")
    try:
        for i in range(1, 4):
            cheie = f"imagine_{i}"
            imagine = date_formular.get(cheie)
            date_json[cheie] = None
            if imagine:
                extensie = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "GIF": "gif"}[imagine.image.format]
                nume = stocare.save(f"{stampila}_{i}.{extensie}", imagine)
                salvate.append(nume)
                date_json[cheie] = nume
        with open(temporar, "x", encoding="utf-8", opener=lambda ruta, flags: os.open(ruta, flags, 0o600)) as iesire:
            json.dump(date_json, iesire, ensure_ascii=False, indent=2)
        temporar.replace(cale)
    except OSError:
        temporar.unlink(missing_ok=True)
        for nume in salvate:
            stocare.delete(nume)
        raise


def contact(request):
    from .views import inregistreaza_accesare
    inregistreaza_accesare(request)
    formular = FormularContact(
        request.POST if request.method == "POST" else None, request.FILES or None,
        initial={"cod": signing.dumps(secrets.token_hex(16), salt="brunch.contact")},
    )
    if request.method == "POST":
        if formular.is_valid():
            try:
                salveaza_mesaj(request, formular.cleaned_data)
            except OSError as eroare:
                from .conturi import alerta_admini
                logger.exception("Nu s-a putut salva mesajul de contact.")
                alerta_admini(
                    "Eroare la salvarea unui mesaj",
                    f"{type(eroare).__name__}: {eroare.strerror or eroare}. Verificați permisiunile și spațiul folderului de contact.",
                    eroare=True,
                )
                messages.error(request, "Mesajul nu a putut fi salvat. Încearcă din nou.")
            else:
                messages.success(request, "Mesajul a fost trimis.")
                return redirect("brunch:contact")
        else:
            messages.error(request, "Verifică datele marcate în formular.")
    optiuni = {tip.pk: list(tip.departamente.values("id", "nume")) for tip in TipMesaj.objects.prefetch_related("departamente")}
    return render(request, "brunch/contact.html", {"formular": formular, "optiuni_departamente": optiuni})


def poate_citi(request):
    return request.user.has_perm("brunch.citeste_mesaje")


def mesaje_contact(request):
    if not poate_citi(request):
        from .permisiuni import interzis
        return interzis(request, mesaj="Nu ai voie să citești mesajele de contact.")
    cod = request.GET.get("departament")
    departament = get_object_or_404(Departament, cod=cod) if cod else None
    data = request.GET.get("data", "")
    rezultate = []
    if data:
        try:
            if not re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", data):
                raise ValueError
            date.fromisoformat(data + {4: "-01-01", 7: "-01", 10: ""}[len(data)])
        except ValueError:
            messages.error(request, "Folosește o dată validă în format AAAA, AAAA-LL sau AAAA-LL-ZZ.")
            departament = None
    if departament:
        for fisier in sorted((RADACINA / departament.cod).glob("mesaj_*.json"), reverse=True):
            with fisier.open(encoding="utf-8") as sursa:
                date_json = json.load(sursa)
            if date_json["primit_la"].startswith(data):
                rezultate.append(date_json)
    return render(request, "brunch/mesaje_contact.html", {
        "departamente": Departament.objects.all(), "departament": departament, "rezultate": rezultate, "data": data,
    })


def imagine_mesaj(request, cod, nume):
    if not poate_citi(request):
        from .permisiuni import interzis
        return interzis(request, mesaj="Nu ai voie să accesezi imaginile mesajelor.")
    departament = get_object_or_404(Departament, cod=cod)
    if not re.fullmatch(r"[0-9]+\.[0-9]{6}_[123]\.(jpg|png|webp|gif)", nume):
        raise Http404
    try:
        fisier = (RADACINA / departament.cod / nume).open("rb")
    except FileNotFoundError as eroare:
        raise Http404 from eroare
    return FileResponse(fisier)
