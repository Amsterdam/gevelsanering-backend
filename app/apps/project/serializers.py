from django.db import transaction
from rest_framework import serializers

from apps.adres.models import Address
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
        fields = ("id", "email", "telefoon", "voornaam", "achternaam", "rol")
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
    num_adressen = serializers.SerializerMethodField()
    num_uitvoeringsprojecten = serializers.SerializerMethodField()

    class Meta:
        model = SaneringsProject
        fields = (
            "id",
            "naam",
            "num_adressen",
            "num_uitvoeringsprojecten",
            "contactpersoon",
            "contactpersoon_id",
        )
        read_only_fields = ("id",)

    def get_num_adressen(self, obj) -> int:
        if hasattr(obj, "num_adressen"):
            return obj.num_adressen
        return obj.saneringsadres_set.count()

    def get_num_uitvoeringsprojecten(self, obj) -> int:
        if hasattr(obj, "num_uitvoeringsprojecten"):
            return obj.num_uitvoeringsprojecten
        return obj.uitvoeringsproject_set.count()


class UitvoeringsProjectSerializer(ProjectContactSerializer):
    num_adressen = serializers.SerializerMethodField()

    class Meta:
        model = UitvoeringsProject
        fields = (
            "id",
            "naam",
            "num_adressen",
            "saneringsproject",
            "contactpersoon",
            "contactpersoon_id",
        )
        read_only_fields = ("id", "saneringsproject")

    def get_num_adressen(self, obj) -> int:
        if hasattr(obj, "num_adressen"):
            return obj.num_adressen
        return obj.uitvoeringsadres_set.count()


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


class AddSaneringsAdresSerializer(serializers.ModelSerializer):
    adres_id = serializers.PrimaryKeyRelatedField(
        queryset=Address.objects.all(), source="adres"
    )

    class Meta:
        model = SaneringsAdres
        fields = ("adres_id", "status")


class AddUitvoeringsAdresSerializer(serializers.ModelSerializer):
    sanerings_adres_id = serializers.PrimaryKeyRelatedField(
        queryset=SaneringsAdres.objects.all(), source="sanerings_adres"
    )

    class Meta:
        model = UitvoeringsAdres
        fields = ("sanerings_adres_id", "status")

    def validate_sanerings_adres_id(self, value):
        project = self.context["uitvoeringsproject"]
        if value.sanerings_project_id != project.saneringsproject_id:
            raise serializers.ValidationError(
                "The address must belong to the parent saneringsproject."
            )
        return value
