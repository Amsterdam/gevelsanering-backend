from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.project.models import SaneringsProject, UitvoeringsProject
from apps.project.serializers import (
    AddSaneringsAdresSerializer,
    AddUitvoeringsAdresSerializer,
    SaneringsAdresSerializer,
    SaneringsProjectSerializer,
    UitvoeringsAdresSerializer,
    UitvoeringsProjectDetailSerializer,
    UitvoeringsProjectSerializer,
    UpdateUitvoeringsProjectSerializer,
)


class SaneringsProjectViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    queryset = (
        SaneringsProject.objects.select_related("contactpersoon")
        .annotate(
            num_adressen=Count("saneringsadres", distinct=True),
            num_uitvoeringsprojecten=Count("uitvoeringsproject", distinct=True),
        )
        .order_by("id")
    )
    serializer_class = SaneringsProjectSerializer

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="naam",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Filter by a case-insensitive partial match on the project name.",
            )
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        naam = self.request.query_params.get("naam")
        if naam:
            queryset = queryset.filter(naam__icontains=naam)
        return queryset

    @extend_schema(
        methods=["GET"],
        parameters=[
            OpenApiParameter(
                name="zoek",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Search street name or postal code using a case-insensitive partial match.",
            ),
            OpenApiParameter(
                name="status",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Filter by an exact status match.",
            ),
        ],
        responses=SaneringsAdresSerializer(many=True),
    )
    @extend_schema(
        methods=["POST"],
        request=AddSaneringsAdresSerializer,
        responses={201: SaneringsAdresSerializer},
    )
    @action(
        detail=True, methods=["get", "post"], serializer_class=SaneringsAdresSerializer
    )
    def adressen(self, request, pk=None):
        project = self.get_object()
        if request.method == "POST":
            serializer = AddSaneringsAdresSerializer(
                data=request.data, context=self.get_serializer_context()
            )
            serializer.is_valid(raise_exception=True)
            instance = serializer.save(sanerings_project=project)
            return Response(
                self.get_serializer(instance).data, status=status.HTTP_201_CREATED
            )

        queryset = project.saneringsadres_set.select_related("adres").order_by("id")
        zoek = request.query_params.get("zoek")
        if zoek:
            queryset = queryset.filter(
                Q(adres__street_name__icontains=zoek)
                | Q(adres__postal_code__icontains=zoek)
            )
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(queryset, many=True).data)

    @extend_schema(
        description=(
            "Remove a saneringsadres link using its id from the address list. "
            "The address record is kept. Removal is blocked while uitvoeringsadres "
            "links reference this saneringsadres."
        ),
        parameters=[
            OpenApiParameter(
                name="adres_id",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.PATH,
            )
        ],
        responses={
            204: None,
            409: OpenApiResponse(
                description="The saneringsadres is still linked to uitvoeringsproject."
            ),
        },
    )
    @action(
        detail=True,
        methods=["delete"],
        url_path=r"adressen/(?P<adres_id>\d+)",
        url_name="adres-detail",
    )
    def remove_adres(self, request, pk=None, adres_id=None):
        project = self.get_object()
        with transaction.atomic():
            adres = get_object_or_404(
                project.saneringsadres_set.select_for_update(), pk=adres_id
            )
            if adres.uitvoeringsadres_set.exists():
                return Response(
                    {
                        "detail": (
                            "Remove the uitvoeringsproject address links before "
                            "removing this saneringsadres."
                        )
                    },
                    status=status.HTTP_409_CONFLICT,
                )
            adres.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        methods=["GET"], responses=UitvoeringsProjectSerializer(many=True)
    )
    @extend_schema(
        methods=["POST"], responses={201: UitvoeringsProjectDetailSerializer}
    )
    @action(
        detail=True,
        methods=["get", "post"],
        serializer_class=UitvoeringsProjectSerializer,
    )
    def uitvoeringsprojecten(self, request, pk=None):
        project = self.get_object()
        if request.method == "POST":
            serializer = self.get_serializer(
                data=request.data,
                context={**self.get_serializer_context(), "saneringsproject": project},
            )
            serializer.is_valid(raise_exception=True)
            instance = serializer.save(saneringsproject=project)
            return Response(
                UitvoeringsProjectDetailSerializer(instance).data,
                status=status.HTTP_201_CREATED,
            )

        queryset = (
            project.uitvoeringsproject_set.select_related("contactpersoon")
            .annotate(num_adressen=Count("uitvoeringsadres"))
            .order_by("id")
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(queryset, many=True).data)


class UitvoeringsProjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        UitvoeringsProject.objects.select_related("contactpersoon")
        .annotate(num_adressen=Count("uitvoeringsadres"))
        .order_by("id")
    )
    serializer_class = UitvoeringsProjectSerializer

    @extend_schema(responses=UitvoeringsProjectDetailSerializer)
    def retrieve(self, request, pk=None):
        return Response(UitvoeringsProjectDetailSerializer(self.get_object()).data)

    @extend_schema(
        description="Change the name and the addresses of an uitvoeringsproject.",
        request=UpdateUitvoeringsProjectSerializer,
        responses=UitvoeringsProjectDetailSerializer,
    )
    def partial_update(self, request, pk=None):
        project = self.get_object()
        serializer = UpdateUitvoeringsProjectSerializer(
            project, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        # Get it again: the number of addresses was counted before the change.
        return Response(UitvoeringsProjectDetailSerializer(self.get_object()).data)

    @extend_schema(methods=["GET"], responses=UitvoeringsAdresSerializer(many=True))
    @extend_schema(
        methods=["POST"],
        request=AddUitvoeringsAdresSerializer,
        responses={201: UitvoeringsAdresSerializer},
    )
    @action(
        detail=True, methods=["get", "post"], serializer_class=UitvoeringsAdresSerializer
    )
    def adressen(self, request, pk=None):
        project = self.get_object()
        if request.method == "POST":
            serializer = AddUitvoeringsAdresSerializer(
                data=request.data,
                context={**self.get_serializer_context(), "uitvoeringsproject": project},
            )
            serializer.is_valid(raise_exception=True)
            instance = serializer.save(uitvoerings_project=project)
            return Response(
                self.get_serializer(instance).data, status=status.HTTP_201_CREATED
            )

        queryset = project.uitvoeringsadres_set.select_related(
            "sanerings_adres__adres"
        ).order_by("id")
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(queryset, many=True).data)

    @extend_schema(
        description=(
            "Remove an uitvoeringsadres link using its id from the address list. "
            "The saneringsadres and address records are kept."
        ),
        parameters=[
            OpenApiParameter(
                name="adres_id",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.PATH,
            )
        ],
        responses={204: None},
    )
    @action(
        detail=True,
        methods=["delete"],
        url_path=r"adressen/(?P<adres_id>\d+)",
        url_name="adres-detail",
    )
    def remove_adres(self, request, pk=None, adres_id=None):
        project = self.get_object()
        adres = get_object_or_404(project.uitvoeringsadres_set, pk=adres_id)
        adres.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
