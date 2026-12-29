from django import template

from brunch.sql_jurnal import comenzi_curente


register = template.Library()


@register.simple_tag(takes_context=True)
def sql_accesare(context, accesare):
    request = context["request"]
    if accesare.pk == request.id_accesare_jurnal:
        return comenzi_curente(request)
    return accesare.comenzi_sql


@register.simple_tag(takes_context=True)
def total_comenzi_sql(context, accesari):
    return sum(len(sql_accesare(context, accesare)) for accesare in accesari)
