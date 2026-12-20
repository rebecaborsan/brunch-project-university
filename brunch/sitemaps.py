from django.contrib.sitemaps import GenericSitemap, Sitemap
from django.urls import reverse

from .models import Categorie, Preparat


class PaginiPublice(Sitemap):
    def items(self):
        return ["index", "despre", "istoric", "produse", "contact"]

    def location(self, item):
        return reverse(f"brunch:{item}")


def sitemaps():
    return {
        "pagini": PaginiPublice,
        "produse": GenericSitemap({"queryset": Preparat.objects.all(), "date_field": "data_adaugare"}),
        "categorii": GenericSitemap({"queryset": Categorie.objects.filter(preparate__isnull=False).distinct()}),
    }
