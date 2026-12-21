from apps.adres.models import Address
from rest_framework import serializers


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = (
            "bag_id",
            "city",
            "full_address",
            "housing_corporation",
            "id",
            "lat",
            "lng",
            "number",
            "nummeraanduiding_id",
            "postal_code",
            "street_name",
            "suffix",
            "suffix_letter",
        )
        read_only_fields = (
            "city",
            "full_address",
            "id",
            "lat",
            "lng",
            "number",
            "postal_code",
            "street_name",
            "suffix",
            "suffix_letter",
        )
        extra_kwargs = {"bag_id": {"validators": []}}


class AddressTinySerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = (
            "bag_id",
            "street_name",
            "number",
            "suffix_letter",
            "suffix",
            "postal_code",
            "city",
            "lat",
            "lng",
        )
        read_only_fields = (
            "bag_id",
            "street_name",
            "number",
            "suffix_letter",
            "suffix",
            "postal_code",
            "city",
            "lat",
            "lng",
        )


class AddressSimplifiedSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = (
            "street_name",
            "postal_code",
            "city",
            "number",
            "suffix_letter",
            "suffix",
        )
