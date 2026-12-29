from django.apps import AppConfig


class BrunchConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'brunch'

    def ready(self):
        from django.db.models.signals import post_migrate
        from . import cache_site, feedback
        from .roluri import creeaza_roluri
        post_migrate.connect(creeaza_roluri, sender=self, dispatch_uid="brunch.roluri")
