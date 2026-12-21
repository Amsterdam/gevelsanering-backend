from django.db import transaction
from rest_framework import serializers

from apps.adres.serializers import AddressTinySerializer
from apps.project.models import (
    ContactPersoon,
    SaneringsAdres,
    SaneringsProject,
    UitvoeringsAdres,
    UitvoeringsProject,
)


class ContactPersoonSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactPersoon
        fields = ("id", "email", "telefoon", "naam", "rol")
        read_only_fields = ("id",)


class SaneringsProjectSerializer(serializers.ModelSerializer):
    contactpersoon = ContactPersoonSerializer()

    class Meta:
        model = SaneringsProject
        fields = ("id", "naam", "contactpersoon")
        read_only_fields = ("id",)

    @transaction.atomic
    def create(self, validated_data):
        contactpersoon = ContactPersoon.objects.create(
            **validated_data.pop("contactpersoon")
        )
        return SaneringsProject.objects.create(
            contactpersoon=contactpersoon, **validated_data
        )


class UitvoeringsProjectSerializer(serializers.ModelSerializer):
    contactpersoon = ContactPersoonSerializer()

    class Meta:
        model = UitvoeringsProject
        fields = ("id", "saneringsproject", "contactpersoon")
        read_only_fields = ("id", "saneringsproject")

    @transaction.atomic
    def create(self, validated_data):
        contactpersoon = ContactPersoon.objects.create(
            **validated_data.pop("contactpersoon")
        )
        return UitvoeringsProject.objects.create(
            contactpersoon=contactpersoon, **validated_data
        )


class ProjectAddressSerializer(AddressTinySerializer):
    class Meta(AddressTinySerializer.Meta):
        fields = ("id", "full_address") + AddressTinySerializer.Meta.fields
        read_only_fields = fields


class SaneringsAdresSerializer(serializers.ModelSerializer):
    adres = ProjectAddressSerializer(read_only=True)

    class Meta:
        model = SaneringsAdres
        fields = ("id", "sanerings_project", "adres", "status")
        read_only_fields = fields


class UitvoeringsAdresSerializer(serializers.ModelSerializer):
    sanerings_adres = SaneringsAdresSerializer(read_only=True)

    class Meta:
        model = UitvoeringsAdres
        fields = ("id", "uitvoerings_project", "sanerings_adres", "status")
        read_only_fields = fields
