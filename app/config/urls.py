"""
URL configuration for app project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path

from apps.adres.views import AddressViewSet
from apps.project.views import SaneringsProjectViewSet, UitvoeringsProjectViewSet
from config import settings

router = DefaultRouter()
router.register("addresses", AddressViewSet, basename="addresses")
router.register("saneringsprojecten", SaneringsProjectViewSet, basename="saneringsproject")
router.register("uitvoeringsprojecten", UitvoeringsProjectViewSet, basename="uitvoeringsproject")

def ok(request):
    return HttpResponse("OK", status=200)

urlpatterns = [
    path("startup/", ok),
    path("", ok),
    path("admin/", admin.site.urls),
    # API Routing
    path("api/v1/", include(router.urls)),
]

if not settings.ENVIRONMENT == "production":
    urlpatterns += [
        # Swagger/OpenAPI documentation
        path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
        path(
            "api/v1/swagger/",
            SpectacularSwaggerView.as_view(url_name="schema"),
            name="swagger-ui",
        ),
    ]
