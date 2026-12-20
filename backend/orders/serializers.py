from rest_framework import serializers

from cart.cart import CartLine
from catalog.models import Drug

from .models import Order, OrderItem, PickupPoint
from .services import OrderError, place_order


class PickupPointSerializer(serializers.ModelSerializer):
    class Meta:
        model = PickupPoint
        fields = ["id", "name", "address", "working_hours"]


class OrderItemSerializer(serializers.ModelSerializer):
    # В API препарат называется product (см. ProductSerializer); в модели это drug.
    product_id = serializers.IntegerField(source="drug_id")
    title = serializers.CharField(source="drug.name", read_only=True)
    quantity = serializers.IntegerField(min_value=1, max_value=99)

    class Meta:
        model = OrderItem
        fields = ["product_id", "title", "price", "quantity"]
        read_only_fields = ["price"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    pickup_point = serializers.PrimaryKeyRelatedField(
        queryset=PickupPoint.objects.filter(is_active=True), allow_null=True, required=False
    )
    pickup_point_display = serializers.CharField(source="pickup_point", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    delivery_method_display = serializers.CharField(
        source="get_delivery_method_display", read_only=True
    )
    total_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    can_be_cancelled = serializers.BooleanField(read_only=True)
    # Статусы, в которые заказ можно перевести сейчас: React рисует по ним кнопки,
    # а сервер проверяет переход по той же таблице (Order.TRANSITIONS).
    allowed_transitions = serializers.ListField(child=serializers.CharField(), read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "status",
            "status_display",
            "delivery_method",
            "delivery_method_display",
            "pickup_point",
            "pickup_point_display",
            "full_name",
            "phone",
            "address",
            "comment",
            "created_at",
            "items",
            "total_price",
            "can_be_cancelled",
            "allowed_transitions",
        ]
        # Всё, что клиент задавать не вправе, сериализатор молча игнорирует.
        read_only_fields = ["id", "status", "created_at"]

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("В заказе нет ни одной позиции.")
        quantities = {}
        for item in items:
            drug_id = item["drug_id"]
            if drug_id in quantities:
                raise serializers.ValidationError("Один препарат указан в заказе дважды.")
            quantities[drug_id] = item["quantity"]
        drugs = Drug.objects.in_bulk(quantities)
        missing = [drug_id for drug_id in quantities if drug_id not in drugs]
        if missing:
            raise serializers.ValidationError(f"Препарат не найден: {missing[0]}.")
        # Дальше работает сервис из лабораторной №0.3: ему нужны строки корзины.
        return [CartLine(drugs[drug_id], quantity) for drug_id, quantity in quantities.items()]

    def validate(self, attrs):
        # То же правило, что в OrderForm.clean: адрес нужен доставке, пункт — самовывозу.
        method = attrs.get("delivery_method", Order.DeliveryMethod.DELIVERY)
        if method == Order.DeliveryMethod.DELIVERY:
            if not attrs.get("address", "").strip():
                raise serializers.ValidationError({"address": "Укажите адрес доставки."})
            attrs["pickup_point"] = None
        else:
            if not attrs.get("pickup_point"):
                raise serializers.ValidationError({"pickup_point": "Выберите пункт выдачи."})
            attrs["address"] = ""
        attrs["delivery_method"] = method
        return attrs

    def create(self, validated_data):
        cart_lines = validated_data.pop("items")
        try:
            # Остатки, цены, правило про рецептурные препараты, транзакция — в сервисе.
            return place_order(self.context["request"].user, validated_data, cart_lines)
        except OrderError as error:
            raise serializers.ValidationError({"detail": str(error)}) from error
