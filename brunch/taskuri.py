from .facturi import retrimite_facturi
from .feedback import solicita_feedback
import json
import logging
import os
import shutil
import tempfile
from datetime import timedelta
from zipfile import ZIP_DEFLATED, ZipFile

from django.conf import settings
from django.core.mail import send_mass_mail
from django.db import transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.template.loader import render_to_string
from django.utils import timezone

from .conturi import alerta_admini
from .models import Accesare, IncercareAutentificare, LotPreparat, Preparat, User
from .programare import every


logger = logging.getLogger("brunch")


def sterge_conturi_neconfirmate():
    limita = timezone.now() - timedelta(hours=settings.EXPIRA_CONT_NECONFIRMAT_ORE)
    candidati = User.objects.filter(
        email_confirmat=False, reconfirmare_email=False, is_staff=False, is_superuser=False, date_joined__lt=limita,
    )
    for pk in candidati.values_list("pk", flat=True).iterator():
        try:
            with transaction.atomic():
                utilizator = candidati.select_for_update().filter(pk=pk).first()
                if utilizator:
                    utilizator.delete()
                    transaction.on_commit(lambda pk=pk: logger.info("Cont neconfirmat sters: %s.", pk))
        except ProtectedError:
            logger.warning("Contul neconfirmat %s are comenzi si a fost pastrat.", pk)


def newsletter():
    acum = timezone.localtime()
    limita = acum - timedelta(minutes=settings.NEWSLETTER_VECHIME_MINUTE)
    produse = list(Preparat.objects.filter(disponibil=True, stoc__gt=0).order_by("pk"))
    if not produse:
        produse = list(Preparat.objects.filter(disponibil=True).order_by("pk"))
    saptamana = acum.date().toordinal() // 7
    rotite = []
    if produse:
        index = saptamana % len(produse)
        rotite = (produse[index:] + produse[:index])[:3]
    destinatari = User.objects.filter(
        date_joined__lte=limita, email_confirmat=True, is_active=True, blocat=False,
    ).exclude(email="")
    editia = acum.date().isoformat()
    pachet = []
    for utilizator in destinatari.iterator():
        text = render_to_string("brunch/email/newsletter.txt", {
            "utilizator": utilizator, "preparate": rotite, "editia": editia,
        })
        pachet.append((f"Noutăți Brunch & Bloom · {editia}", text, settings.DEFAULT_FROM_EMAIL, [utilizator.email]))
    logger.info("Newsletter %s: %s e-mailuri trimise.", editia, send_mass_mail(pachet) if pachet else 0)


def curata_incercari():
    limita = timezone.now() - timedelta(minutes=settings.FEREASTRA_LOGIN_MINUTE)
    numar, _ = IncercareAutentificare.objects.filter(data__lt=limita).delete()
    logger.debug("Incercari vechi de autentificare eliminate: %s.", numar)


def verifica_loturi():
    acum = timezone.now()
    pana_la = acum + timedelta(days=settings.LOTURI_EXPIRA_IN_ZILE)
    loturi = LotPreparat.objects.filter(data_expirare__gt=acum, data_expirare__lte=pana_la).select_related("preparat", "sediu")
    linii = [f"{lot.preparat.nume}, lotul {lot.numar_lot}, {lot.sediu.nume}: {timezone.localtime(lot.data_expirare):%d.%m %H:%M}"
             for lot in loturi]
    if linii:
        alerta_admini("Loturi care expiră în curând", "\n".join(linii))


def notifica_profiluri():
    acum = timezone.now()
    limita = acum - timedelta(days=settings.PROFIL_NOTIFICARE_ZILE)
    lipsa = Q(profil__isnull=True) | Q(profil__adresa="") | Q(profil__cod_postal="")
    vechime = Q(ultima_notificare_profil__lte=limita) | Q(ultima_notificare_profil__isnull=True, date_joined__lte=limita)
    numar = User.objects.filter(lipsa, vechime, is_active=True, blocat=False, email_confirmat=True).update(
        notificare_profil=True, ultima_notificare_profil=acum,
    )
    logger.info("Notificari de profil activate: %s.", numar)


def arhiveaza_accesari():
    folder = settings.ARHIVA_FOLDER
    limita = timezone.now() - timedelta(days=settings.ACCESARI_VECHI_ZILE)
    with transaction.atomic():
        selectate = Accesare.objects.select_for_update().filter(data__lt=limita).order_by("pk")
        randuri = list(selectate.values("id", "ip_client", "url", "parametri", "data", "comenzi_sql"))
        if not randuri:
            return
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        arhive = sorted(folder.glob("accesari-*.zip"))
        numar = int(arhive[-1].stem.rsplit("-", 1)[-1]) if arhive else 1
        curenta = folder / f"accesari-{numar:06d}.zip"
        ramase = {rand["id"]: rand for rand in randuri}
        # La reluare, sarim peste accesarile deja arhivate.
        for arhiva in arhive:
            with ZipFile(arhiva) as zip_fisier:
                for intrare in zip_fisier.namelist():
                    if intrare.startswith("accesari_"):
                        for rand in json.loads(zip_fisier.read(intrare)):
                            ramase.pop(rand["id"], None)
        if ramase:
            for rand in ramase.values():
                rand["data"] = rand["data"].isoformat()
            nume = f"accesari_{min(ramase)}_{max(ramase)}.json"
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temporar:
                nume_temporar = temporar.name
            try:
                if curenta.exists():
                    shutil.copyfile(curenta, nume_temporar)
                with ZipFile(nume_temporar, "a", compression=ZIP_DEFLATED) as arhiva:
                    arhiva.writestr(nume, json.dumps(list(ramase.values()), ensure_ascii=False))
                os.replace(nume_temporar, curenta)
            finally:
                if os.path.exists(nume_temporar):
                    os.unlink(nume_temporar)
        if curenta.stat().st_size > settings.ARHIVA_MAX_OCTETI:
            urmatoarea = folder / f"accesari-{numar + 1:06d}.zip"
            if not urmatoarea.exists():
                with ZipFile(urmatoarea, "x"):
                    pass
                urmatoarea.chmod(0o600)
        Accesare.objects.filter(pk__in=[rand["id"] for rand in randuri]).delete()
        logger.info("Accesari arhivate: %s.", len(randuri))


def taskuri_programate():
    return [
        (every().minute, solicita_feedback),
        (every().minute, retrimite_facturi),
        (every(settings.CURATA_CONTURI_LA_MINUTE).minute, sterge_conturi_neconfirmate),
        (every().saptamanal(settings.NEWSLETTER_ZI).la(settings.NEWSLETTER_ORA), newsletter),
        (every(settings.CURATA_INCERCARI_LA_MINUTE).minute, curata_incercari),
        (every().saptamanal(settings.LOTURI_ZI).la(settings.LOTURI_ORA), verifica_loturi),
        (every(settings.ARHIVA_LA_LUNI).penultima_zi.la(settings.ARHIVA_ORA), arhiveaza_accesari),
        (every().zilnic.la(settings.PROFIL_ORA), notifica_profiluri),
    ]
