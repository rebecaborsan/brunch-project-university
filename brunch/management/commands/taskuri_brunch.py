import logging
from time import sleep

from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.utils import timezone

from ...models import ExecutieProgramata
from ...taskuri import taskuri_programate


logger = logging.getLogger("brunch")


class Command(BaseCommand):
    help = "Porneste taskurile programate. Cu --o-data, verifica o singura data ce trebuie sa ruleze."

    def add_arguments(self, parser):
        parser.add_argument("--o-data", action="store_true")

    def handle(self, *args, **options):
        while True:
            acum = timezone.localtime()
            for programare, functie in taskuri_programate():
                fereastra = programare.fereastra(acum)
                if fereastra is None:
                    continue
                try:
                    with transaction.atomic(), connection.cursor() as cursor:
                        cursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [38294127])
                        if not cursor.fetchone()[0]:
                            continue
                        executie, _ = ExecutieProgramata.objects.get_or_create(
                            nume=functie.__name__, defaults={"ultima_fereastra": ""},
                        )
                        if executie.ultima_fereastra != fereastra:
                            functie()
                            executie.ultima_fereastra = fereastra
                            executie.save(update_fields=["ultima_fereastra"])
                except Exception:
                    logger.error("Taskul programat %s a esuat.", functie.__name__, exc_info=True)
            if options["o_data"]:
                return
            sleep(20)
