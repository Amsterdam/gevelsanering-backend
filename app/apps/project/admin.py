from django.contrib import admin

from apps.project.models import (
    ContactPersoon,
    SaneringsAdres,
    SaneringsProject,
    UitvoeringsAdres,
    UitvoeringsProject,
)


@admin.register(ContactPersoon)
class ContactPersoonAdmin(admin.ModelAdmin):
    ordering = ("achternaam", "voornaam", "id")
    list_display = ("voornaam", "achternaam", "email", "telefoon", "rol")
    search_fields = ("voornaam", "achternaam", "email", "telefoon", "rol")
    list_filter = ("rol",)


class SaneringsAdresInline(admin.TabularInline):
    model = SaneringsAdres
    autocomplete_fields = ("adres",)
    extra = 0
    show_change_link = True


class UitvoeringsAdresInline(admin.TabularInline):
    model = UitvoeringsAdres
    autocomplete_fields = ("sanerings_adres",)
    extra = 0
    show_change_link = True


@admin.register(SaneringsProject)
class SaneringsProjectAdmin(admin.ModelAdmin):
    ordering = ("naam", "id")
    list_display = ("id", "naam", "contactpersoon")
    search_fields = (
        "naam",
        "contactpersoon__voornaam",
        "contactpersoon__achternaam",
        "contactpersoon__email",
    )
    autocomplete_fields = ("contactpersoon",)
    list_select_related = ("contactpersoon",)
    inlines = (SaneringsAdresInline,)


@admin.register(UitvoeringsProject)
class UitvoeringsProjectAdmin(admin.ModelAdmin):
    ordering = ("id",)
    list_display = ("id", "saneringsproject", "contactpersoon")
    search_fields = (
        "saneringsproject__naam",
        "contactpersoon__voornaam",
        "contactpersoon__achternaam",
        "contactpersoon__email",
    )
    autocomplete_fields = ("saneringsproject", "contactpersoon")
    list_select_related = ("saneringsproject", "contactpersoon")
    inlines = (UitvoeringsAdresInline,)


@admin.register(SaneringsAdres)
class SaneringsAdresAdmin(admin.ModelAdmin):
    ordering = ("id",)
    list_display = ("id", "sanerings_project", "adres", "status")
    search_fields = (
        "sanerings_project__naam",
        "adres__bag_id",
        "adres__street_name",
        "adres__postal_code",
    )
    list_filter = ("status",)
    autocomplete_fields = ("sanerings_project", "adres")
    list_select_related = ("sanerings_project", "adres")


@admin.register(UitvoeringsAdres)
class UitvoeringsAdresAdmin(admin.ModelAdmin):
    ordering = ("id",)
    list_display = ("id", "uitvoerings_project", "sanerings_adres", "status")
    search_fields = (
        "uitvoerings_project__saneringsproject__naam",
        "sanerings_adres__adres__bag_id",
        "sanerings_adres__adres__street_name",
        "sanerings_adres__adres__postal_code",
    )
    list_filter = ("status",)
    autocomplete_fields = ("uitvoerings_project", "sanerings_adres")
    list_select_related = (
        "uitvoerings_project__saneringsproject",
        "sanerings_adres__sanerings_project",
        "sanerings_adres__adres",
    )
