from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from accounts.permissions import IsManager
from catalog.api import LowerSearchFilter, StableOrderingFilter
from catalog.models import ActiveSubstance, Drug
from orders.models import Order
from orders.services import InvalidTransitionError, change_status

from .serializers import ManagerOrderSerializer, ManagerProductSerializer, SubstanceSerializer


class StaffPagination(PageNumberPagination):
    page_size = 10


class ManagerOrderViewSet(viewsets.ReadOnlyModelViewSet):
    """Заказы всех покупателей. GET ?status=new — фильтр по статусу."""

    permission_classes = [IsManager]
    serializer_class = ManagerOrderSerializer
    pagination_class = StaffPagination

    def get_queryset(self):
        queryset = Order.objects.select_related("user", "pickup_point").prefetch_related(
            "items__drug"
        )
        status = self.request.query_params.get("status")
        if status:
            if status not in Order.Status.values:
                raise serializers.ValidationError({"status": "Неизвестный статус."})
            queryset = queryset.filter(status=status)
        return queryset

    @action(detail=True, methods=["post"], url_path="status")
    def set_status(self, request, pk=None):
        """POST /api/manager/orders/<id>/status/ {"status": "confirmed"} — только допустимый переход."""
        order = self.get_object()
        new_status = request.data.get("status")
        if new_status not in Order.Status.values:
            raise serializers.ValidationError({"status": "Укажите существующий статус заказа."})
        try:
            change_status(order, new_status)
        except InvalidTransitionError as error:
            raise serializers.ValidationError({"detail": str(error)}) from error
        return Response(self.get_serializer(order).data)


class ManagerProductViewSet(viewsets.ModelViewSet):
    """Каталог для сотрудников: все препараты, включая скрытые. Создание и правка — JSON или
    multipart (фото). Удаления нет: препарат может быть в заказах, его скрывают (is_active)."""

    permission_classes = [IsManager]
    serializer_class = ManagerProductSerializer
    pagination_class = StaffPagination
    filter_backends = [LowerSearchFilter, StableOrderingFilter]
    search_fields = ["search_index"]
    ordering_fields = ["name", "price", "stock", "updated_at"]
    ordering = ["name"]
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_queryset(self):
        queryset = Drug.objects.select_related("category", "substance")
        params = self.request.query_params
        if params.get("out_of_stock") in ("1", "true"):
            queryset = queryset.filter(stock=0)
        if params.get("hidden") in ("1", "true"):
            queryset = queryset.filter(is_active=False)
        return queryset


class ManagerSubstanceViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsManager]
    queryset = ActiveSubstance.objects.all()
    serializer_class = SubstanceSerializer
    pagination_class = None


