import csv

from django.contrib import admin, messages
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.html import format_html

from .models import Categorie, Departament, Furnizor, Ingredient, LotPreparat, Preparat, Profil, Sediu, TipMesaj, User


admin.site.site_title = "Administrare Brunch & Bloom"
admin.site.site_header = "Brunch & Bloom · Administrare"
admin.site.index_title = "Panoul localului"
admin.site.site_url = reverse_lazy("brunch:index")


class AutentificareAdmin(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.blocat:
            raise ValidationError("Contul a fost blocat de un moderator.")
        if user.suspendat_pana and user.suspendat_pana > timezone.now():
            raise ValidationError("Contul este suspendat temporar.")
        if not user.email_confirmat and not user.is_superuser:
            raise ValidationError("Confirmă adresa de e-mail înainte de a te conecta.")


admin.site.login_form = AutentificareAdmin



@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nume", "culoare", "ordine_afisare")
    search_fields = ("nume", "descriere")
    search_help_text = "Caută în numele și descrierea categoriei."


@admin.register(Furnizor)
class FurnizorAdmin(admin.ModelAdmin):
    list_display = ("nume", "telefon", "email")
    search_fields = ("nume", "email")
    search_help_text = "Caută după nume sau e-mail."


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ("nume", "furnizor", "email_furnizor", "alergen")
    search_fields = ("nume", "furnizor__nume")
    search_help_text = "Caută după numele ingredientului sau al furnizorului."

    @admin.display(description="E-mail furnizor", ordering="furnizor__email")
    def email_furnizor(self, ingredient):
        return ingredient.furnizor.email


@admin.register(Sediu)
class SediuAdmin(admin.ModelAdmin):
    list_display = ("nume", "adresa", "telefon")
    search_fields = ("nume", "adresa")
    search_help_text = "Caută după nume sau adresă."


@admin.register(Preparat)
class PreparatAdmin(admin.ModelAdmin):
    list_display = ("nume", "pret_formatat", "categorie", "stoc", "disponibil", "gramaj", "tip")
    list_filter = ("categorie", "tip", "disponibil", "vegetarian")
    list_per_page = 5
    ordering = ("-pret", "nume")
    search_fields = ("nume", "descriere")
    search_help_text = "Caută în denumirea și descrierea preparatului."
    filter_horizontal = ("ingrediente",)
    fieldsets = (
        (None, {"fields": ("nume", "categorie", "ingrediente", "pret", "gramaj", "calorii",
                           "tip", "vegetarian", "disponibil", "stoc", "data_adaugare")}),
        ("Informații opționale", {"classes": ("collapse",), "fields": ("descriere", "imagine", "taguri", "data_lansare")}),
    )
    actions = ("exporta_csv", "marcheaza_disponibile")

    @admin.display(description="Preț", ordering="pret")
    def pret_formatat(self, preparat):
        return format_html('<strong style="color:#8f431d">{} lei</strong>', preparat.pret)

    @admin.action(description="Exportă preparatele selectate în CSV", permissions=["view"])
    def exporta_csv(self, request, queryset):
        raspuns = HttpResponse(content_type="text/csv; charset=utf-8")
        raspuns["Content-Disposition"] = 'attachment; filename="preparate.csv"'
        scriitor = csv.writer(raspuns)
        scriitor.writerow(("Nume", "Preț", "Stoc"))
        for nume, pret, stoc in queryset.values_list("nume", "pret", "stoc"):
            scriitor.writerow(("'" + nume if nume.lstrip().startswith(("=", "+", "-", "@")) else nume, pret, stoc))
        return raspuns

    @admin.action(description="Marchează preparatele selectate ca disponibile", permissions=["change"])
    def marcheaza_disponibile(self, request, queryset):
        numar = queryset.update(disponibil=True)
        self.message_user(request, f"Preparatele marcate ca disponibile: {numar}.", messages.SUCCESS)


@admin.register(LotPreparat)
class LotPreparatAdmin(admin.ModelAdmin):
    list_display = ("numar_lot", "preparat", "sediu", "data_preparare", "data_expirare", "cantitate")
    search_fields = ("preparat__nume", "sediu__nume")
    search_help_text = "Caută după numele preparatului sau al sediului."


@admin.register(Departament)
class DepartamentAdmin(admin.ModelAdmin):
    search_fields = ("nume", "cod")
    search_help_text = "Caută după nume sau cod."


@admin.register(TipMesaj)
class TipMesajAdmin(admin.ModelAdmin):
    search_fields = ("nume", "cod")
    search_help_text = "Caută după nume sau cod."
    filter_horizontal = ("departamente",)


class ProfilInline(admin.StackedInline):
    model = Profil
    extra = 0


@admin.register(User)
class UtilizatorAdmin(UserAdmin):
    search_fields = ("username", "email")
    search_help_text = "Caută după numele de utilizator sau e-mail."
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "stare")
    list_filter = (*UserAdmin.list_filter, "blocat", "email_confirmat")
    fieldsets = (*UserAdmin.fieldsets, ("Date Brunch & Bloom", {
        "fields": ("telefon", "oras", "tara", "email_confirmat", "blocat", "data_blocarii"),
    }))
    readonly_fields = ("data_blocarii",)
    inlines = [ProfilInline]

    def este_moderator(self, request):
        return not request.user.is_superuser and request.user.groups.filter(name="Moderatori").exists()

    def get_fieldsets(self, request, obj=None):
        if self.este_moderator(request):
            return ((None, {"fields": ("username", "first_name", "last_name", "email", "blocat", "data_blocarii")}),)
        return super().get_fieldsets(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if self.este_moderator(request):
            return ("username", "data_blocarii")
        return super().get_readonly_fields(request, obj)

    def get_inlines(self, request, obj):
        return [] if obj is None or self.este_moderator(request) else super().get_inlines(request, obj)

    def has_change_permission(self, request, obj=None):
        if self.este_moderator(request) and obj and (obj.is_staff or obj.is_superuser):
            return obj.pk == request.user.pk
        return super().has_change_permission(request, obj)

    def has_add_permission(self, request):
        return not self.este_moderator(request) and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return not self.este_moderator(request) and super().has_delete_permission(request, obj)

    def user_change_password(self, request, id, form_url=""):
        if self.este_moderator(request):
            raise PermissionDenied
        return super().user_change_password(request, id, form_url)

    @admin.display(description="Stare", ordering="blocat")
    def stare(self, utilizator):
        if utilizator.blocat:
            return format_html('<span class="utilizator-blocat">{}</span>', "Blocat")
        return "Activ"

    def save_model(self, request, obj, form, change):
        if "blocat" in form.changed_data:
            obj.data_blocarii = timezone.now() if obj.blocat else None
        super().save_model(request, obj, form, change)
        if "blocat" in form.changed_data:
            from .conturi import trimite_email
            stare = "blocat" if obj.blocat else "deblocat"
            transaction.on_commit(lambda: trimite_email(
                "Starea contului", f"Contul tău Brunch & Bloom a fost {stare} de un moderator.", obj.email,
            ))
