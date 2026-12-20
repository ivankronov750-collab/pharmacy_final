from django.urls import include, path
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.routers import DefaultRouter

from .models import Order, PickupPoint
from .serializers import OrderSerializer, PickupPointSerializer
from .services import InvalidTransitionError, cancel_order


class OrderViewSet(viewsets.ModelViewSet):
    """Заказы текущего пользователя. Менять и удалять заказ через API нельзя."""

    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        # Чужие заказы не попадают в выборку, поэтому для них ответ 404
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("pickup_point")
            .prefetch_related("items__drug")
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """POST /api/orders/<id>/cancel/ — отмена нового заказа, препараты возвращаются на склад."""
        order = self.get_object()
        try:
            cancel_order(order)
        except InvalidTransitionError as error:
            raise serializers.ValidationError({"detail": str(error)}) from error
        return Response(self.get_serializer(order).data)


class PickupPointViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PickupPoint.objects.filter(is_active=True)
    serializer_class = PickupPointSerializer
    permission_classes = [permissions.AllowAny]


router = DefaultRouter()
router.register("orders", OrderViewSet, basename="order")
router.register("pickup-points", PickupPointViewSet, basename="pickup-point")

urlpatterns = [path("", include(router.urls))]
