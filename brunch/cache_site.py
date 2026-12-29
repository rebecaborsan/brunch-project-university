from uuid import uuid4

from django.core.cache import cache
from django.core.cache.utils import make_template_fragment_key
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Categorie, Preparat, Profil, User


@receiver([post_save, post_delete], sender=Categorie)
@receiver([post_save, post_delete], sender=Preparat)
def invalideaza_meniul(sender, **kwargs):
    transaction.on_commit(lambda: cache.delete(make_template_fragment_key("categorii_meniu")))


@receiver([post_save, post_delete], sender=Profil)
@receiver(post_save, sender=User)
def invalideaza_profilul(sender, instance, **kwargs):
    pk = instance.pk if sender is User else instance.utilizator_id
    transaction.on_commit(lambda: cache.set(f"profil-versiune:{pk}", uuid4().hex, timeout=None))
