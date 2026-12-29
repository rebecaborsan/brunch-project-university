import json
import logging
import os
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .facturi import scrie_factura, trimite_factura
from .models import Comanda, LinieComanda, Preparat, User
from .views import inregistreaza_accesare

logger = logging.getLogger("brunch")
MAX_ID = 2 ** 63 - 1


def cos_virtual(request):
    inregistreaza_accesare(request)
    return render(request, "brunch/cos.html")


@require_GET
def articole_cos(request):
    try:
        iduri = {int(valoare) for valoare in request.GET.getlist("id")}
        if any(not 0 < pk <= MAX_ID for pk in iduri):
            raise ValueError
    except ValueError:
        return JsonResponse({"eroare": "Produsele trimise nu sunt valide."}, status=400)
    produse = Preparat.objects.filter(pk__in=iduri)
    return JsonResponse({"produse": [
        {"id": p.pk, "nume": p.nume, "stoc": p.stoc if p.disponibil else 0,
         "pret": int(p.pret * 100), "url": p.get_absolute_url()} for p in produse
    ]})


@require_POST
def cumpara(request):
    if not request.user.is_authenticated:
        return JsonResponse({"eroare": "Autentifică-te pentru a plasa comanda."}, status=401)
    try:
        date = json.loads(request.body)
        cheie = UUID(date["cheie"])
        cos = date["produse"]
        if not isinstance(cos, dict) or not cos:
            raise ValueError
        cantitati = {int(pk): cantitate for pk, cantitate in cos.items()}
        if len(cantitati) != len(cos) or any(
            not 0 < pk <= MAX_ID or type(n) is not int or n < 1 for pk, n in cantitati.items()
        ):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({"eroare": "Coșul nu conține cantități valide."}, status=400)

    cale = None
    try:
        with transaction.atomic():
            utilizator = User.objects.select_for_update().get(pk=request.user.pk)
            comanda = Comanda.objects.filter(cheie_cumparare=cheie).first()
            if comanda and comanda.utilizator_id != utilizator.pk:
                return JsonResponse({"eroare": "Reîncarcă pagina înainte de a trimite comanda."}, status=409)
            if not comanda:
                if not utilizator.email or utilizator.blocat:
                    return JsonResponse({"eroare": "Contul trebuie să aibă o adresă de e-mail activă."}, status=403)
                produse = list(Preparat.objects.select_for_update(of=("self",)).select_related("categorie")
                               .prefetch_related("ingrediente").filter(pk__in=cantitati).order_by("pk"))
                if len(produse) != len(cantitati):
                    return JsonResponse({"eroare": "Un produs nu mai face parte din catalog."}, status=409)
                for produs in produse:
                    if not produs.disponibil or cantitati[produs.pk] > produs.stoc:
                        return JsonResponse({"eroare": f"Stoc insuficient pentru {produs.nume}."}, status=409)

                # Validarea Django a numelui permite puncte si caractere Unicode.
                if "/" in utilizator.username or "\\" in utilizator.username or utilizator.username in (".", ".."):
                    return JsonResponse({"eroare": "Numele contului nu poate fi folosit pentru factură."}, status=400)
                acum = timezone.now()
                relativa = f"{utilizator.username}/factura-{int(acum.timestamp())}.pdf"
                folder = settings.FACTURI_FOLDER
                folder.mkdir(mode=0o700, exist_ok=True)
                destinatie = folder / relativa
                destinatie.parent.mkdir(mode=0o700, exist_ok=True)
                try:
                    descriptor = os.open(destinatie, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                except FileExistsError:
                    return JsonResponse({"eroare": "Trimite comanda din nou peste o secundă."}, status=409)
                cale = destinatie

                with os.fdopen(descriptor, "wb") as factura:
                    comanda = Comanda.objects.create(
                        utilizator=utilizator, data_inregistrarii=acum, data_ridicarii=acum,
                        cheie_cumparare=cheie, cale_factura=relativa, destinatar_factura=utilizator.email,
                        adresa_site=request.build_absolute_uri("/").rstrip("/"),
                    )
                    linii = [
                        LinieComanda.objects.create(comanda=comanda, preparat=p, cantitate=cantitati[p.pk],
                                                    pret_unitar=p.pret) for p in produse
                    ]
                    scrie_factura(factura, comanda, linii)
                for produs in produse:
                    produs.stoc -= cantitati[produs.pk]
                Preparat.objects.bulk_update(produse, ["stoc"])
    except Exception:
        if cale:
            cale.unlink(missing_ok=True)
        logger.exception("Comanda nu a putut fi salvata.")
        return JsonResponse({"eroare": "Comanda nu a putut fi salvată. Încearcă din nou."}, status=503)

    trimisa = trimite_factura(comanda.pk)
    return JsonResponse({"comanda": comanda.pk, "factura_trimisa": trimisa})
