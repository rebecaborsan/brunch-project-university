from django.conf import settings
from django.contrib.auth.backends import BaseBackend
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST


def interzis(request, titlu="", mesaj="Nu ai permisiunea de a accesa această resursă."):
    numar = request.session.get("numar_403", 0) + 1
    request.session["numar_403"] = numar
    return render(request, "brunch/403.html", {
        "titlu": titlu, "mesaj_personalizat": mesaj, "numar": numar,
        "prag": settings.N_MAX_403,
    }, status=403)


def eroare_403(request, exception):
    return interzis(request)


@require_POST
def activeaza_oferta(request):
    if not request.user.is_authenticated:
        return interzis(request, "Eroare afisare oferta", "Nu ai voie să vizualizezi oferta")
    request.session["vizualizeaza_oferta"] = request.user.pk
    return redirect("brunch:oferta")


def oferta(request):
    if not request.user.is_authenticated or request.session.get("vizualizeaza_oferta") != request.user.pk:
        return interzis(request, "Eroare afisare oferta", "Nu ai voie să vizualizezi oferta")
    return render(request, "brunch/oferta.html")


def pagina_interzisa(request):
    return interzis(request)


class PermisiuniSesiune(BaseBackend):
    def get_user_permissions(self, user_obj, obj=None):
        if obj is None and getattr(user_obj, "oferta_din_sesiune", False):
            return {"brunch.vizualizeaza_oferta"}
        return set()
