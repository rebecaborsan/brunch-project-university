import logging
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from .models import Comanda

logger = logging.getLogger("brunch")


def scrie_factura(cale, comanda, linii):
    font = Path(__file__).parent / "fonturi" / "DejaVuSans.ttf"
    pdfmetrics.registerFont(TTFont("Factura", str(font)))
    stiluri = getSampleStyleSheet()
    for nume in ("Normal", "Title", "Heading2"):
        stiluri[nume].fontName = "Factura"
        stiluri[nume].textColor = colors.HexColor("#28382F")
    stiluri["Title"].backColor = colors.HexColor("#E6EBD9")

    continut = []

    def rand(text, stil="Normal"):
        continut.append(Paragraph(text, stiluri[stil]))

    client = comanda.utilizator
    profil = getattr(client, "profil", None)
    moment = timezone.localtime(comanda.data_inregistrarii)
    rand(f"{escape(settings.FIRMA['nume'])} | Factură #{comanda.pk}", "Title")
    rand(f"Data comenzii: {moment:%d.%m.%Y %H:%M}")
    rand(escape(f"Client: {client.first_name} {client.last_name} ({client.username})"))
    rand(escape(f"E-mail: {client.email} | Telefon: {client.telefon}"))
    rand(escape(f"Localitate: {client.oras}, {client.tara}"))
    if profil and (profil.adresa or profil.cod_postal):
        rand(escape(f"Adresă: {profil.adresa} {profil.cod_postal}"))
    rand(escape(f"Suport administrator: {settings.ADMINS[0][1]}"))

    for linie in linii:
        produs = linie.preparat
        link = quoteattr(comanda.adresa_site + produs.get_absolute_url())
        rand(f'<link href={link} color="#3C624A"><u>{escape(produs.nume)}</u></link>', "Heading2")
        rand(escape(produs.descriere or ""))
        date = [
            f"Cod produs: {produs.pk}", f"Categorie: {produs.categorie.nume}",
            f"Porție: {produs.gramaj} {'ml' if produs.tip == 'bautura' else 'g'}",
            f"Calorii: {produs.calorii} kcal", f"Tip: {produs.get_tip_display()}",
            f"Vegetarian: {'Da' if produs.vegetarian else 'Nu'}",
            f"Disponibil la cumpărare: {'Da' if produs.disponibil else 'Nu'}",
            f"Stoc înainte de comandă: {produs.stoc}",
            f"Data lansării: {produs.data_lansare or '-'}",
            f"Data adăugării: {timezone.localtime(produs.data_adaugare):%d.%m.%Y}",
            "Ingrediente: " + (", ".join(i.nume + (" (alergen)" if i.alergen else "")
                                       for i in produs.ingrediente.all()) or "-"),
            "Taguri: " + (", ".join(produs.taguri) or "-"),
        ]
        rand(escape(" | ".join(date)))
        rand(f"Cantitate: {linie.cantitate} | Preț unitar: {linie.pret_unitar:.2f} RON | "
             f"Subtotal: {linie.pret_unitar * linie.cantitate:.2f} RON")

    total = sum(linie.pret_unitar * linie.cantitate for linie in linii)
    cantitate = sum(linie.cantitate for linie in linii)
    continut.append(Spacer(1, 16))
    rand(f"Total produse: {cantitate} | Total de plată: {total:.2f} RON", "Title")
    SimpleDocTemplate(cale, title=f"Factura Brunch & Bloom #{comanda.pk}").build(continut)


def trimite_factura(id_comanda):
    try:
        with transaction.atomic():
            comanda = Comanda.objects.select_for_update().get(pk=id_comanda)
            if comanda.factura_trimisa:
                return True
            email = EmailMessage(
                f"Factura comenzii #{comanda.pk}",
                "Îți mulțumim pentru comandă. Factura este în atașament.",
                settings.DEFAULT_FROM_EMAIL, [comanda.destinatar_factura],
            )
            email.attach_file(settings.FACTURI_FOLDER / comanda.cale_factura, "application/pdf")
            if email.send() != 1:
                return False
            comanda.factura_trimisa = True
            comanda.save(update_fields=["factura_trimisa"])
            return True
    except Exception:
        logger.exception("Factura comenzii %s este in asteptare.", id_comanda)
        return False


def retrimite_facturi():
    for comanda in Comanda.objects.filter(factura_trimisa=False).exclude(cale_factura=""):
        trimite_factura(comanda.pk)
