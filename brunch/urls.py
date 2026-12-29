from django.urls import path, re_path

from . import catalog, contact, conturi, cos, feedback, permisiuni, views
from .promotii import promotii


app_name = "brunch"
urlpatterns = [
    path("", views.index, name="index"),
    path("info", views.info, name="info"),
    path("log", views.log, name="log"),
    path("despre", views.despre, name="despre"),
    path("istoric", views.istoric, name="istoric"),
    path("produse", catalog.produse, name="produse"),
    path("produse/<int:id>", catalog.detaliu_produs, name="detaliu_produs"),
    path("categorii/<path:nume>", catalog.produse, name="categorie"),
    path("adauga_produs", catalog.adauga_produs, name="adauga_produs"),
    path("contact", contact.contact, name="contact"),
    path("mesaje", contact.mesaje_contact, name="mesaje"),
    path("mesaje/imagini/<slug:cod>/<str:nume>", contact.imagine_mesaj, name="imagine_mesaj"),
    path("cos_virtual", cos.cos_virtual, name="cos_virtual"),
    path("cos_virtual/articole", cos.articole_cos, name="articole_cos"),
    path("cos_virtual/cumpara", cos.cumpara, name="cumpara"),
    path("produse/<int:id>/evaluare", feedback.evalueaza, name="evalueaza"),
    path("meniu_sezon", catalog.meniu_sezon, name="meniu_sezon"),
    path("en/seasonal-menu", catalog.meniu_sezon, {"limba": "en"}, name="meniu_sezon_en"),
    path("evenimente", views.evenimente, name="evenimente"),
    path("inregistrare", conturi.inregistrare, name="inregistrare"),
    path("login", conturi.autentificare, name="login"),
    path("logout", conturi.iesire, name="logout"),
    path("profil", conturi.profil, name="profil"),
    path("profil/actualizeaza", conturi.actualizeaza_profil, name="actualizeaza_profil"),
    path("profil/parola", conturi.schimba_parola, name="schimba_parola"),
    path("confirma_mail/<str:cod>/", conturi.confirma_mail, name="confirma_mail"),
    path("retrimite_confirmare", conturi.retrimite_confirmare, name="retrimite_confirmare"),
    path("cere_deblocare", conturi.cere_deblocare, name="cere_deblocare"),
    path("cere_deblocare/<str:token>/", conturi.cere_deblocare, name="cere_deblocare"),
    path("deblocheaza/<str:cod>/", conturi.deblocheaza, name="deblocheaza"),
    path("promotii", promotii, name="promotii"),
    path("interzis", permisiuni.pagina_interzisa, name="interzis"),
    path("activeaza_oferta", permisiuni.activeaza_oferta, name="activeaza_oferta"),
    path("oferta", permisiuni.oferta, name="oferta"),
    re_path(r"^accesare(?P<id>[0-9]+)$", views.detaliu_accesare, name="accesare"),
]
