from uuid import uuid4

from django.core.cache import cache
from django.views.decorators.cache import cache_page, never_cache
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.vary import vary_on_cookie

import logging
import secrets
import string
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.core import signing
from django.core.mail import EmailMultiAlternatives, mail_admins
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from django.views.decorators.http import require_POST

from .forms_conturi import Autentificare, DateProfil, Inregistrare
from .models import IncercareAutentificare, User, Vizualizare


logger = logging.getLogger("brunch")


def alerta_admini(subiect, text, *, eroare=False):
    stil = "background:#a22222;color:white;" if eroare else ""
    html = format_html('<h1 style="color:red">{}</h1><p style="{}">{}</p>', subiect, stil, text)
    try:
        mail_admins(subiect, text, html_message=html)
    except Exception:
        logger.critical("Nu s-a putut livra o alerta catre administratori.", exc_info=True)


def trimite_email(subiect, text, destinatar, html=None):
    if not destinatar:
        return
    try:
        mesaj = EmailMultiAlternatives(subiect, text, settings.DEFAULT_FROM_EMAIL, [destinatar])
        if html:
            mesaj.attach_alternative(html, "text/html")
        mesaj.send()
    except Exception:
        logger.error("Nu s-a putut trimite e-mailul.", exc_info=True)


def link_absolut(request, ruta, *args):
    return request.build_absolute_uri(reverse(ruta, args=args))


def confirma_prin_email(request, utilizator):
    alfabet = string.ascii_letters + string.digits
    utilizator.cod = "".join(secrets.choice(alfabet) for _ in range(40))
    utilizator.cod_generat_la = timezone.now()
    utilizator.save(update_fields=["cod", "cod_generat_la"])
    context = {
        "utilizator": utilizator,
        "link": link_absolut(request, "brunch:confirma_mail", utilizator.cod),
        "sigla": request.build_absolute_uri(static("brunch/imagini/sigla.svg")),
    }
    text = render_to_string("brunch/email/confirmare.txt", context)
    html = render_to_string("brunch/email/confirmare.html", context)
    transaction.on_commit(lambda: trimite_email("Confirmă adresa pentru Brunch & Bloom", text, utilizator.email, html))


def inregistrare(request):
    formular = Inregistrare(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if formular.is_valid():
            try:
                with transaction.atomic():
                    utilizator = formular.save()
                    confirma_prin_email(request, utilizator)
            except IntegrityError:
                logger.error("Contul nu a putut fi salvat.", exc_info=True)
                formular.add_error("username", "Numele de utilizator nu mai este disponibil.")
            else:
                logger.info("A fost inregistrat utilizatorul %s.", utilizator.pk)
                messages.info(request, "Verifică e-mailul pentru a activa contul.")
                return redirect("brunch:login")
        elif formular.has_error("username", "rezervat"):
            email = formular.cleaned_data.get("email", "adresă indisponibilă")
            alerta_admini("cineva incearca sa ne preia site-ul", f"Adresa declarată: {email}")
            logger.warning("Incercare de inregistrare cu numele rezervat admin.")
    return render(request, "brunch/formular.html", {
        "formular": formular, "titlu": "Creează un cont", "buton": "Înregistrează-te",
    })


def confirma_mail(request, cod):
    with transaction.atomic():
        utilizator = User.objects.select_for_update().filter(cod=cod).first()
        if utilizator and utilizator.email_confirmat:
            stare, status = "Adresa de e-mail a fost deja confirmată.", 200
        elif not utilizator or not utilizator.cod_generat_la or (
            utilizator.cod_generat_la + timedelta(hours=settings.CONFIRMARE_ORE) <= timezone.now()
        ):
            stare, status = "Linkul a expirat sau nu este valid. Poți cere unul nou la autentificare.", 400
        else:
            utilizator.email_confirmat = True
            utilizator.reconfirmare_email = False
            utilizator.save(update_fields=["email_confirmat", "reconfirmare_email"])
            stare, status = "Bun venit! Acum îți poți accesa profilul și oferta disponibilă pe site.", 200
            logger.info("Adresa utilizatorului %s a fost confirmata.", utilizator.pk)
    return render(request, "brunch/confirmare.html", {"stare": stare, "titlu": "Confirmarea adresei"}, status=status)


def incercari_recente(username, acum):
    incercari = IncercareAutentificare.objects.filter(username=username)
    incercari.filter(data__lt=acum - timedelta(minutes=settings.FEREASTRA_LOGIN_MINUTE)).delete()
    return incercari


def resetare_suspendare(utilizator):
    utilizator.suspendat_pana = None
    utilizator.cod_deblocare = None
    utilizator.save(update_fields=["suspendat_pana", "cod_deblocare"])
    IncercareAutentificare.objects.filter(username=utilizator.username).delete()


def inregistreaza_esec(request, utilizator, username, incercari, acum):
    try:
        from ipaddress import ip_address
        ip = str(ip_address(request.ip_client))
    except ValueError:
        ip = None
    IncercareAutentificare.objects.create(username=username, ip=ip)
    total = incercari.count()
    if total == settings.INCERCARI_ALERTA:
        text = f"Utilizator: {username}\nIP: {ip or 'indisponibil'}"
        transaction.on_commit(lambda: alerta_admini("Logari suspecte", text))
        logger.warning("Prea multe incercari de conectare pentru %s.", username)
        if utilizator:
            transaction.on_commit(lambda: trimite_email(
                "Încercări de autentificare", "Am detectat conectări eșuate. Îți recomandăm să schimbi parola.",
                utilizator.email,
            ))
    if utilizator and total > settings.INCERCARI_SUSPENDARE:
        utilizator.suspendat_pana = acum + timedelta(minutes=settings.SUSPENDARE_MINUTE)
        utilizator.save(update_fields=["suspendat_pana"])
        token = signing.dumps(utilizator.pk, salt="brunch.cere-deblocare")
        link = link_absolut(request, "brunch:cere_deblocare", token)
        html = format_html('<p>Contul este suspendat până la {}.</p><p><a href="{}">Cere deblocare</a></p>',
                           timezone.localtime(utilizator.suspendat_pana), link)
        transaction.on_commit(lambda: trimite_email(
            "Cont suspendat temporar", f"Poți cere deblocarea la {link}", utilizator.email, html,
        ))
        logger.warning("Cont suspendat temporar pentru utilizatorul %s.", utilizator.pk)


def mesaj_suspendare(request, utilizator):
    request.session["cere_deblocare"] = utilizator.pk
    moment = timezone.localtime(utilizator.suspendat_pana).strftime("%d.%m.%Y %H:%M")
    messages.error(request, f"Contul este suspendat temporar. Deblocarea automată are loc la {moment}.")


def autentificare(request):
    formular = Autentificare(request.POST if request.method == "POST" else None)
    if formular.is_valid():
        username = formular.cleaned_data["username"]
        acum = timezone.now()
        with transaction.atomic():
            utilizator = User.objects.select_for_update().filter(username=username).first()
            incercari = incercari_recente(username, acum)
            if utilizator and utilizator.suspendat_pana:
                if utilizator.suspendat_pana > acum:
                    mesaj_suspendare(request, utilizator)
                    return redirect("brunch:login")
                resetare_suspendare(utilizator)
            autentificat = authenticate(request, username=username, password=formular.cleaned_data["password"])
            if autentificat is None:
                inregistreaza_esec(request, utilizator, username, incercari, acum)
                if utilizator and utilizator.suspendat_pana:
                    mesaj_suspendare(request, utilizator)
                    return redirect("brunch:login")
                formular.add_error(None, "Numele de utilizator sau parola nu sunt corecte.")
            else:
                incercari.delete()
                if utilizator.blocat:
                    formular.add_error(None, "Contul tău a fost blocat de un moderator.")
                elif not utilizator.email_confirmat and not utilizator.is_superuser:
                    request.session["retrimite_confirmare"] = utilizator.pk
                    formular.add_error(None, "Confirmă adresa de e-mail înainte de a te conecta.")
                else:
                    login(request, autentificat)
                    request.session.set_expiry(86400 if formular.cleaned_data["retine"] else 0)
                    request.session.pop("retrimite_confirmare", None)
                    request.session.pop("cere_deblocare", None)
                    retine_profil(request, versiune_profil(utilizator.pk))
                    destinatie = request.GET.get("next", "")
                    if url_has_allowed_host_and_scheme(destinatie, {request.get_host()}, require_https=request.is_secure()):
                        return redirect(destinatie)
                    return redirect("brunch:profil")
    return render(request, "brunch/login.html", {
        "formular": formular, "titlu": "Autentificare", "buton": "Conectează-te",
        "retrimite": request.session.get("retrimite_confirmare"),
        "deblocare": request.session.get("cere_deblocare"),
    })


@require_POST
def retrimite_confirmare(request):
    with transaction.atomic():
        utilizator = User.objects.select_for_update().filter(
            pk=request.session.get("retrimite_confirmare"), email_confirmat=False,
        ).first()
        if utilizator:
            if utilizator.cod_generat_la and utilizator.cod_generat_la + timedelta(seconds=30) > timezone.now():
                messages.warning(request, "Așteaptă 30 de secunde înainte de a solicita un nou e-mail.")
            else:
                confirma_prin_email(request, utilizator)
                messages.info(request, "Ți-am retrimis e-mailul de confirmare.")
    return redirect("brunch:login")


def cere_deblocare(request, token=None):
    pk = request.session.get("cere_deblocare")
    if token:
        try:
            pk = signing.loads(token, salt="brunch.cere-deblocare", max_age=settings.SUSPENDARE_MINUTE * 60)
        except signing.BadSignature:
            pk = None
        if request.method == "GET":
            request.session["cere_deblocare"] = pk
            return redirect("brunch:login")
    if request.method != "POST":
        return redirect("brunch:login")
    with transaction.atomic():
        utilizator = User.objects.select_for_update().filter(pk=pk, suspendat_pana__gt=timezone.now()).first()
        if utilizator:
            if not utilizator.cod_deblocare:
                utilizator.cod_deblocare = secrets.token_urlsafe(32)
                utilizator.save(update_fields=["cod_deblocare"])
            link = link_absolut(request, "brunch:deblocheaza", utilizator.cod_deblocare)
            transaction.on_commit(lambda: trimite_email("Deblochează contul", f"Confirmă deblocarea: {link}", utilizator.email))
            messages.info(request, "Verifică e-mailul pentru linkul de deblocare.")
        else:
            request.session.pop("cere_deblocare", None)
    return redirect("brunch:login")


def deblocheaza(request, cod):
    with transaction.atomic():
        utilizator = User.objects.select_for_update().filter(cod_deblocare=cod, suspendat_pana__gt=timezone.now()).first()
        if utilizator:
            resetare_suspendare(utilizator)
            messages.success(request, "Contul a fost deblocat.")
        else:
            messages.warning(request, "Linkul de deblocare a expirat sau a fost deja folosit.")
    request.session.pop("cere_deblocare", None)
    return redirect("brunch:login")


@require_POST
def iesire(request):
    logout(request)
    return redirect("brunch:index")


def versiune_profil(pk):
    return cache.get_or_set(f"profil-versiune:{pk}", lambda: uuid4().hex, timeout=None)


def retine_profil(request, versiune):
    utilizator = request.user
    profil = getattr(utilizator, "profil", None)
    request.session["profil_versiune"] = versiune
    request.session["profil"] = {
        "Nume de utilizator": utilizator.username, "Prenume": utilizator.first_name,
        "Nume": utilizator.last_name, "E-mail": utilizator.email, "Telefon": utilizator.telefon,
        "Oraș": utilizator.oras, "Țară": utilizator.tara,
        "Adresă": profil.adresa if profil else "", "Cod poștal": profil.cod_postal if profil else "",
    }


@vary_on_cookie
def afiseaza_profil(request):
    return render(request, "brunch/profil.html", {"date_profil": request.session["profil"]})


@login_required
@never_cache
def profil(request):
    from .context_processors import inchidere_relatii

    versiune = versiune_profil(request.user.pk)
    if request.session.get("profil_versiune") != versiune or "profil" not in request.session:
        retine_profil(request, versiune)

    # Mesajele se consuma o singura data. Footerul depinde de ora si de IP.
    if len(messages.get_messages(request)):
        return afiseaza_profil(request)
    prefix = f"profil:{request.user.pk}:{versiune}:{request.ip_client}:{timezone.localdate().year}:{inchidere_relatii()}"
    return cache_page(5 * 24 * 60 * 60, key_prefix=prefix)(afiseaza_profil)(request)


@login_required
def actualizeaza_profil(request):
    utilizator = request.user
    email_anterior = utilizator.email
    formular = DateProfil(request.POST if request.method == "POST" else None, instance=utilizator)
    if formular.is_valid():
        if formular.has_changed():
            with transaction.atomic():
                utilizator = formular.save()
                if utilizator.email != email_anterior:
                    utilizator.email_confirmat = False
                    utilizator.reconfirmare_email = True
                    utilizator.save(update_fields=["email_confirmat", "reconfirmare_email"])
                    confirma_prin_email(request, utilizator)
            retine_profil(request, versiune_profil(utilizator.pk))
            messages.success(request, "Datele profilului au fost actualizate.")
            if utilizator.email != email_anterior:
                logout(request)
                messages.info(request, "Confirmă noua adresă de e-mail pentru a te reconecta.")
                return redirect("brunch:login")
            return redirect("brunch:profil")
        messages.info(request, "Nu ai modificat datele profilului.")
        return redirect("brunch:actualizeaza_profil")
    lipsa = [formular.fields[camp].label for camp in ("adresa", "cod_postal") if not formular.initial.get(camp)]
    if lipsa:
        lista = format_html_join("", "<li>{}</li>", ((camp,) for camp in lipsa))
        messages.error(request, format_html("<strong>Câmpuri opționale rămase necompletate</strong><ul>{}</ul>", lista),
                       extra_tags="lipsa-profil")
    return render(request, "brunch/formular.html", {"formular": formular, "titlu": "Actualizează date"})


@login_required
def schimba_parola(request):
    formular = PasswordChangeForm(request.user, request.POST if request.method == "POST" else None)
    if formular.is_valid():
        utilizator = formular.save()
        update_session_auth_hash(request, utilizator)
        messages.success(request, "Parola a fost schimbată.")
        return redirect("brunch:profil")
    return render(request, "brunch/formular.html", {"formular": formular, "titlu": "Schimbă parola"})


def memoreaza_vizualizare(utilizator, produs):
    with transaction.atomic():
        User.objects.select_for_update().get(pk=utilizator.pk)
        lista = Vizualizare.objects.filter(utilizator=utilizator)
        lista.create(utilizator=utilizator, preparat=produs)
        vechi = list(lista.values_list("pk", flat=True)[settings.MAX_VIZUALIZARI:])
        lista.filter(pk__in=vechi).delete()
    logger.debug("Vizualizare salvata pentru preparatul %s.", produs.pk)
