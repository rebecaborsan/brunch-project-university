class IPClientMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.ip_client = request.META.get("REMOTE_ADDR", "")
        return self.get_response(request)


class StareContMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.contrib import messages
        from django.contrib.auth import logout
        from .models import User
        from .permisiuni import interzis

        utilizator = request.user
        if utilizator.is_authenticated:
            utilizator.oferta_din_sesiune = request.session.get("vizualizeaza_oferta") == utilizator.pk
            if utilizator.blocat:
                logout(request)
                return interzis(request, mesaj="Contul tău a fost blocat de un moderator.")
            if utilizator.notificare_profil and User.objects.filter(
                pk=utilizator.pk, notificare_profil=True,
            ).update(notificare_profil=False):
                messages.warning(request, "Completează adresa și codul poștal din profil pentru viitoarele comenzi.")
        return self.get_response(request)
