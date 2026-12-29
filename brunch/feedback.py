import logging
from calendar import monthrange
import re

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import CerereFeedback, LinieComanda, Nota, Preparat, User

logger = logging.getLogger("brunch")


def aniversare(data, luni):
    local = timezone.localtime(data)
    an, index = divmod(local.year * 12 + local.month - 1 + luni, 12)
    luna = index + 1
    zi = min(local.day, monthrange(an, luna)[1])
    return local.replace(year=an, month=luna, day=zi)


@receiver(post_save, sender=LinieComanda)
def programeaza_feedback(sender, instance, created, raw=False, **kwargs):
    if not created or raw:
        return
    comanda = instance.comanda
    if comanda.status == "anulata" or not comanda.adresa_site:
        return
    client, produs = comanda.utilizator_id, instance.preparat_id
    if not Nota.objects.filter(utilizator_id=client, preparat_id=produs).exists():
        CerereFeedback.objects.get_or_create(
            utilizator_id=client, preparat_id=produs,
            defaults={"origine": comanda.data_inregistrarii,
                      "urmatoarea": aniversare(comanda.data_inregistrarii, 1),
                      "adresa_site": comanda.adresa_site},
        )


def solicita_feedback():
    acum = timezone.now()
    scadente = list(CerereFeedback.objects.filter(urmatoarea__lte=acum)
                    .values_list("pk", "utilizator_id"))
    for pk, client in scadente:
        try:
            with transaction.atomic():
                utilizator = User.objects.select_for_update().filter(pk=client).first()
                cerere = (CerereFeedback.objects.select_related("preparat")
                          .filter(pk=pk, urmatoarea__lte=acum).first())
                if not cerere or not utilizator:
                    continue
                if Nota.objects.filter(utilizator_id=client, preparat_id=cerere.preparat_id).exists():
                    cerere.delete()
                    continue
                if utilizator.blocat or not utilizator.email or utilizator.reconfirmare_email:
                    continue

                produs = cerere.preparat
                cale = cerere.adresa_site + reverse("brunch:evalueaza", args=[produs.pk])
                linkuri = [(n, f"{cale}?nota={n}") for n in range(1, 6)]
                context = {"produs": produs, "linkuri": linkuri}
                mesaj = EmailMultiAlternatives(
                    f"Cum ți s-a părut {produs.nume}?",
                    render_to_string("brunch/email/feedback.txt", context),
                    settings.DEFAULT_FROM_EMAIL, [utilizator.email],
                )
                mesaj.attach_alternative(render_to_string("brunch/email/feedback.html", context), "text/html")
                if mesaj.send() != 1:
                    continue
                cerere.luna += 1
                while aniversare(cerere.origine, cerere.luna) <= acum:
                    cerere.luna += 1
                cerere.urmatoarea = aniversare(cerere.origine, cerere.luna)
                cerere.save(update_fields=["luna", "urmatoarea"])
        except Exception:
            logger.exception("Cererea de feedback %s va fi reluata.", pk)


@login_required
@require_http_methods(["GET", "POST"])
def evalueaza(request, id):
    valoare = request.GET.get("nota", "")
    if not re.fullmatch(r"[1-5]", valoare):
        return render(request, "brunch/rating.html", {
            "mesaj": "Nota trebuie să fie un număr între 1 și 5.",
        }, status=400)

    produs = get_object_or_404(Preparat, pk=id)
    client = request.user.pk
    eligibil = LinieComanda.objects.filter(comanda__utilizator_id=client, preparat=produs).exclude(
        comanda__status="anulata")
    if not eligibil.exists():
        return render(request, "brunch/rating.html", {
            "mesaj": "Poți evalua doar un preparat pe care l-ai cumpărat.",
        }, status=403)
    context = {"produs": produs, "nota": valoare}
    if request.method == "POST":
        with transaction.atomic():
            User.objects.select_for_update().get(pk=client)
            _, creata = Nota.objects.get_or_create(
                utilizator_id=client, preparat=produs, defaults={"stele": int(valoare)},
            )
            CerereFeedback.objects.filter(utilizator_id=client, preparat=produs).delete()
        context["mesaj"] = "Mulțumim pentru evaluare!" if creata else "Ai evaluat deja acest preparat."
    elif Nota.objects.filter(utilizator_id=client, preparat=produs).exists():
        context["mesaj"] = "Ai evaluat deja acest preparat."
    return render(request, "brunch/rating.html", context)
