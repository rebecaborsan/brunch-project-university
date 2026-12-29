from datetime import datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re

from django import template
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.html import format_html

from brunch.models import Preparat, Vizualizare

register = template.Library()
FOTOGRAFII = json.loads((Path(__file__).parents[1] / "date" / "fotografii_catalog.json").read_text())


@register.simple_tag
def produsul_zilei():
    acum = timezone.localtime()
    maine = datetime.combine(acum.date() + timedelta(days=1), time.min, tzinfo=acum.tzinfo)
    cheie = f"produsul-zilei:{acum.date()}"
    secunde = max(1, int(maine.timestamp() - acum.timestamp() + 0.999))
    produs = cache.get_or_set(
        cheie,
        lambda: Preparat.objects.filter(stoc__gt=0, disponibil=True).order_by("?").first(),
        secunde,
    )
    if produs is None:
        return ""
    return format_html(
        '<aside class="produsul-zilei"><span aria-hidden="true">✷</span> '
        '<strong>Produsul zilei</strong> <a href="{}">{}</a></aside>',
        produs.get_absolute_url(), produs.nume,
    )


class PretEuro(template.Node):
    def __init__(self, continut):
        self.continut = continut

    def render(self, context):
        text = self.continut.render(context).strip()
        potrivire = re.fullmatch(r"Pre[țt]:\s*([0-9]+(?:[,.][0-9]+)?)\s+RON", text)
        if not potrivire:
            return text
        suma = Decimal(potrivire[1].replace(",", "."))
        euro = (suma / Decimal(settings.CURS_EUR)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return format_html('<span class="pret-dublu" tabindex="0">{} <span class="pret-euro">({} EUR)</span></span>',
                           text, number_format(euro, decimal_pos=2))


@register.tag
def pret_euro(parser, token):
    continut = parser.parse(("endpret_euro",))
    parser.delete_first_token()
    return PretEuro(continut)


@register.inclusion_tag("brunch/vizualizate.html", takes_context=True)
def vizualizate_astazi(context):
    utilizator = context["request"].user
    if not utilizator.is_authenticated:
        return {"vizualizate": []}

    selectate = {}
    vizualizari = Vizualizare.objects.filter(utilizator=utilizator, data__date=timezone.localdate())
    for vizualizare in vizualizari.select_related("preparat"):
        selectate.setdefault(vizualizare.preparat_id, vizualizare.preparat)
        if len(selectate) == settings.VIZ_PROD:
            break
    return {"vizualizate": selectate.values()}


@register.simple_tag
def fotografie_catalog(produs):
    return FOTOGRAFII.get(produs.nume, "")
