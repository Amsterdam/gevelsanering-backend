from django.contrib import admin

from apps.adres.models import Address


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    ordering = ("street_name", "number", "id")
    list_display = ("id", "full_address", "bag_id", "nummeraanduiding_id")
    search_fields = (
        "bag_id",
        "nummeraanduiding_id",
        "street_name",
        "postal_code",
        "city",
    )
    list_filter = ("city",)
