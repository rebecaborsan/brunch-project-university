from time import perf_counter

from django.db import connection
from django.template.context_processors import debug

from .models import Accesare


def comenzi_curente(request):
    comenzi = request.comenzi_sql.copy()
    # Procesorul Django da duratele pe IP-urile interne. Pastram SQL-ul
    # parametrizat, ca jurnalul sa nu salveze parole sau date din formulare.
    obtine_jurnal = debug(request).get("sql_queries")
    jurnal_django = obtine_jurnal() if obtine_jurnal else []
    if len(jurnal_django) == len(comenzi) and all(
        c["sql"].lstrip().split(" ", 1)[0] == d["sql"].lstrip().split(" ", 1)[0]
        for c, d in zip(comenzi, jurnal_django)
    ):
        return [{"sql": c["sql"], "time": d["time"]} for c, d in zip(comenzi, jurnal_django)]
    return comenzi


class JurnalSQLMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.comenzi_sql = []

        def cronometreaza(execute, sql, params, many, context):
            start = perf_counter()
            try:
                return execute(sql, params, many, context)
            finally:
                request.comenzi_sql.append({"sql": str(sql), "time": f"{perf_counter() - start:.6f}"})

        with connection.execute_wrapper(cronometreaza):
            raspuns = self.get_response(request)
        id_accesare = getattr(request, "id_accesare_jurnal", None)
        if id_accesare:
            Accesare.objects.filter(pk=id_accesare).update(comenzi_sql=comenzi_curente(request))
        return raspuns
