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

# The status of an address that is added with a new uitvoeringsproject.
STATUS_NEW = "Nieuw"


def clean_sanerings_adres_ids(saneringsproject, value):
    ids = set(value)
    if saneringsproject.saneringsadres_set.filter(pk__in=ids).count() != len(ids):
        raise serializers.ValidationError(
            "The addresses must belong to the parent saneringsproject."
        )
    return sorted(ids)


def add_uitvoeringsadressen(project, sanerings_adres_ids):
    UitvoeringsAdres.objects.bulk_create(
        UitvoeringsAdres(
            uitvoerings_project=project,
            sanerings_adres_id=sanerings_adres_id,
            status=STATUS_NEW,
        )
        for sanerings_adres_id in sanerings_adres_ids
    )


class ContactPersoonSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactPersoon
        fields = ("id", "email", "telefoon", "voornaam", "achternaam", "rol")
        read_only_fields = ("id",)


class ProjectContactSerializer(serializers.ModelSerializer):
    contactpersoon_required = True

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
        if (
            self.contactpersoon_required
            and "contactpersoon_id" not in attrs
            and "contactpersoon" not in attrs
        ):
            raise serializers.ValidationError(
                {"contactpersoon": "Provide contactpersoon or contactpersoon_id."}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        contactpersoon = validated_data.pop("contactpersoon_id", None)
        nested_contactpersoon = validated_data.pop("contactpersoon", None)
        if contactpersoon is None and nested_contactpersoon is not None:
            contactpersoon = ContactPersoon.objects.create(**nested_contactpersoon)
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
    contactpersoon_required = False
    contactpersoon = ContactPersoonSerializer(required=False, allow_null=True)
    sanerings_adres_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True,
        help_text="Addresses of the parent saneringsproject to add on creation.",
    )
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
            "sanerings_adres_ids",
        )
        read_only_fields = ("id", "saneringsproject")

    def validate_sanerings_adres_ids(self, value):
        return clean_sanerings_adres_ids(self.context["saneringsproject"], value)

    @transaction.atomic
    def create(self, validated_data):
        sanerings_adres_ids = validated_data.pop("sanerings_adres_ids", [])
        project = super().create(validated_data)
        add_uitvoeringsadressen(project, sanerings_adres_ids)
        return project

    def get_num_adressen(self, obj) -> int:
        if hasattr(obj, "num_adressen"):
            return obj.num_adressen
        return obj.uitvoeringsadres_set.count()


class UitvoeringsProjectDetailSerializer(UitvoeringsProjectSerializer):
    """One uitvoeringsproject, with the ids of all its addresses."""

    sanerings_adres_ids = serializers.SerializerMethodField()

    def get_sanerings_adres_ids(self, obj) -> list[int]:
        return sorted(
            set(obj.uitvoeringsadres_set.values_list("sanerings_adres_id", flat=True))
        )


class UpdateUitvoeringsProjectSerializer(serializers.ModelSerializer):
    sanerings_adres_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text=(
            "All addresses the uitvoeringsproject must have. Addresses that are not "
            "in the list are removed; addresses it already has keep their status."
        ),
    )

    class Meta:
        model = UitvoeringsProject
        fields = ("naam", "sanerings_adres_ids")

    def validate_sanerings_adres_ids(self, value):
        return clean_sanerings_adres_ids(self.instance.saneringsproject, value)

    @transaction.atomic
    def update(self, instance, validated_data):
        ids = validated_data.pop("sanerings_adres_ids", None)
        instance = super().update(instance, validated_data)
        if ids is not None:
            instance.uitvoeringsadres_set.exclude(sanerings_adres_id__in=ids).delete()
            kept = set(
                instance.uitvoeringsadres_set.values_list(
                    "sanerings_adres_id", flat=True
                )
            )
            add_uitvoeringsadressen(instance, [pk for pk in ids if pk not in kept])
        return instance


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
