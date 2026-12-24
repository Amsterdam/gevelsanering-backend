import logging

from apps.adres.models import Address
from apps.adres.serializers import AddressSerializer

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter
from rest_framework import mixins, status
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

logger = logging.getLogger(__name__)

OPEN_CASES_QUERY_PARAMETER = "open_cases"
open_cases = OpenApiParameter(
    name=OPEN_CASES_QUERY_PARAMETER,
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Open Cases",
)


class AddressViewSet(ViewSet, GenericAPIView, mixins.UpdateModelMixin):
    serializer_class = AddressSerializer
    queryset = Address.objects.all()
    lookup_field = "bag_id"
    http_method_names = ["get", "patch", "post"]

    def retrieve(self, request, bag_id=None):
        try:
            address = Address.objects.get(bag_id=bag_id)
        except Address.DoesNotExist:
            return Response(
                {"detail": "Address not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = self.serializer_class(address)
        return Response(serializer.data)

    def update(self, request, bag_id, *args, **kwargs):
        address_instance = Address.objects.get(bag_id=bag_id)
        serializer = self.serializer_class(
            instance=address_instance, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

