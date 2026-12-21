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


class ProjectContactSerializer(serializers.ModelSerializer):
    contactpersoon = ContactPersoonSerializer(required=False)
    contactpersoon_id = serializers.PrimaryKeyRelatedField(
        queryset=ContactPersoon.objects.all(), required=False, write_only=True
    )

    def to_internal_value(self, data):
        if "contactpersoon_id" in data:
            data = data.copy()
            data.pop("contactpersoon", None)
        return super().to_internal_value(data)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if "contactpersoon_id" not in attrs and "contactpersoon" not in attrs:
            raise serializers.ValidationError(
                {"contactpersoon": "Provide contactpersoon or contactpersoon_id."}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        contactpersoon = validated_data.pop("contactpersoon_id", None)
        if contactpersoon is None:
            contactpersoon = ContactPersoon.objects.create(
                **validated_data.pop("contactpersoon")
            )
        validated_data["contactpersoon"] = contactpersoon
        return super().create(validated_data)


class SaneringsProjectSerializer(ProjectContactSerializer):
    class Meta:
        model = SaneringsProject
        fields = ("id", "naam", "contactpersoon", "contactpersoon_id")
        read_only_fields = ("id",)


class UitvoeringsProjectSerializer(ProjectContactSerializer):
    class Meta:
        model = UitvoeringsProject
        fields = ("id", "saneringsproject", "contactpersoon", "contactpersoon_id")
        read_only_fields = ("id", "saneringsproject")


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
