from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.project.models import SaneringsProject, UitvoeringsProject
from apps.project.serializers import (
    SaneringsAdresSerializer,
    SaneringsProjectSerializer,
    UitvoeringsAdresSerializer,
    UitvoeringsProjectSerializer,
)


class SaneringsProjectViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    queryset = SaneringsProject.objects.select_related("contactpersoon").order_by("id")
    serializer_class = SaneringsProjectSerializer

    @extend_schema(responses=SaneringsAdresSerializer(many=True))
    @action(detail=True, serializer_class=SaneringsAdresSerializer)
    def adressen(self, request, pk=None):
        project = self.get_object()
        queryset = project.saneringsadres_set.select_related("adres").order_by("id")
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(queryset, many=True).data)

    @extend_schema(
        methods=["GET"], responses=UitvoeringsProjectSerializer(many=True)
    )
    @extend_schema(
        methods=["POST"], responses={201: UitvoeringsProjectSerializer}
    )
    @action(
        detail=True,
        methods=["get", "post"],
        serializer_class=UitvoeringsProjectSerializer,
    )
    def uitvoeringsprojecten(self, request, pk=None):
        project = self.get_object()
        if request.method == "POST":
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(saneringsproject=project)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        queryset = project.uitvoeringsproject_set.select_related(
            "contactpersoon"
        ).order_by("id")
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(queryset, many=True).data)


class UitvoeringsProjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UitvoeringsProject.objects.select_related("contactpersoon").order_by("id")
    serializer_class = UitvoeringsProjectSerializer

    @extend_schema(responses=UitvoeringsAdresSerializer(many=True))
    @action(detail=True, serializer_class=UitvoeringsAdresSerializer)
    def adressen(self, request, pk=None):
        project = self.get_object()
        queryset = project.uitvoeringsadres_set.select_related(
            "sanerings_adres__adres"
        ).order_by("id")
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(queryset, many=True).data)
