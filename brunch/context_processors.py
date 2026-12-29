import json
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone

from .models import Categorie


PROGRAM = json.loads((Path(__file__).parent / "date" / "program_relatii.json").read_text())


def date_firma(request):
    return {
        "firma": settings.FIRMA,
        "an_curent": datetime.now(ZoneInfo(settings.TIME_ZONE)).year,
    }


def categorii(request):
    return {"categorii_meniu": Categorie.objects.filter(preparate__isnull=False).distinct()}


def inchidere_relatii():
    acum = timezone.localtime()
    orar = PROGRAM[acum.weekday()]
    if orar and time.fromisoformat(orar[0]) <= acum.time() < time.fromisoformat(orar[1]):
        return orar[1]
    return ""


def relatii_clienti(request):
    return {"ora_inchidere_relatii": inchidere_relatii()}
