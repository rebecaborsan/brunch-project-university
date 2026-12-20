from django.contrib.auth.models import Group, Permission


def creeaza_roluri(sender, **kwargs):
    alias = kwargs["using"]
    grupuri = Group.objects.using(alias)
    permisiuni = Permission.objects.using(alias)
    produse, _ = grupuri.get_or_create(name="Administratori_produse")
    produse.permissions.add(*permisiuni.filter(content_type__app_label="brunch", content_type__model="preparat"))
    site, _ = grupuri.get_or_create(name="Administratori_site")
    site.permissions.add(*permisiuni.all())
    moderatori, _ = grupuri.get_or_create(name="Moderatori")
    moderatori.permissions.add(*permisiuni.filter(
        content_type__app_label="brunch", content_type__model="user", codename__in=("view_user", "change_user"),
    ))
