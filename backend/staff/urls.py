from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ManagerOrderViewSet, ManagerProductViewSet, ManagerSubstanceViewSet

router = DefaultRouter()
router.register("orders", ManagerOrderViewSet, basename="manager-order")
router.register("products", ManagerProductViewSet, basename="manager-product")
router.register("substances", ManagerSubstanceViewSet, basename="manager-substance")

urlpatterns = [path("", include(router.urls))]
