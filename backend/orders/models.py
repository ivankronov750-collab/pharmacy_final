from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse

from catalog.models import Drug


class PickupPoint(models.Model):
    name = models.CharField("Название", max_length=150)
    address = models.CharField("Адрес", max_length=255)
    working_hours = models.CharField("Часы работы", max_length=100)
    is_active = models.BooleanField("Работает", default=True)

    class Meta:
        verbose_name = "пункт выдачи"
        verbose_name_plural = "пункты выдачи"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name}, {self.address}"


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новый"
        CONFIRMED = "confirmed", "Подтверждён"
        SHIPPED = "shipped", "Передан в доставку"
        READY = "ready", "Готов к выдаче"
        DONE = "done", "Выполнен"
        CANCELLED = "cancelled", "Отменён"

    class DeliveryMethod(models.TextChoices):
        DELIVERY = "delivery", "Доставка"
        PICKUP = "pickup", "Самовывоз из пункта выдачи"

    # Допустимые переходы статусов. Кроме них действует правило способа получения:
    # «Передан в доставку» — только для доставки, «Готов к выдаче» — только для самовывоза.
    TRANSITIONS = {
        Status.NEW: {Status.CONFIRMED, Status.CANCELLED},
        Status.CONFIRMED: {Status.SHIPPED, Status.READY, Status.CANCELLED},
        Status.SHIPPED: {Status.DONE},
        Status.READY: {Status.DONE},
        Status.DONE: set(),
        Status.CANCELLED: set(),
    }

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Покупатель",
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField("Статус", max_length=20, choices=Status.choices, default=Status.NEW)
    delivery_method = models.CharField(
        "Способ получения",
        max_length=20,
        choices=DeliveryMethod.choices,
        default=DeliveryMethod.DELIVERY,
    )
    pickup_point = models.ForeignKey(
        PickupPoint,
        verbose_name="Пункт выдачи",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="orders",
    )
    full_name = models.CharField("Получатель", max_length=150)
    phone = models.CharField("Телефон", max_length=30)
    address = models.CharField("Адрес доставки", max_length=300, blank=True)
    comment = models.TextField("Комментарий", blank=True)
    created_at = models.DateTimeField("Оформлен", auto_now_add=True)
    updated_at = models.DateTimeField("Изменён", auto_now=True)

    class Meta:
        verbose_name = "заказ"
        verbose_name_plural = "заказы"
        ordering = ["-created_at", "-pk"]
        constraints = [
            # Самовывоз без пункта выдачи или доставка с пунктом выдачи — ошибка данных.
            models.CheckConstraint(
                condition=(
                    Q(delivery_method="pickup", pickup_point__isnull=False)
                    | Q(delivery_method="delivery", pickup_point__isnull=True)
                ),
                name="order_pickup_point_matches_method",
            ),
        ]

    def __str__(self):
        return f"Заказ №{self.pk}"

    def get_absolute_url(self):
        return reverse("orders:detail", args=[self.pk])

    @property
    def total_price(self):
        return sum(item.total for item in self.items.all())

    @property
    def can_be_cancelled(self):
        """Покупатель может отменить только новый заказ."""
        return self.status == self.Status.NEW

    def can_move_to(self, new_status):
        if new_status not in self.TRANSITIONS.get(self.status, set()):
            return False
        if new_status == self.Status.SHIPPED:
            return self.delivery_method == self.DeliveryMethod.DELIVERY
        if new_status == self.Status.READY:
            return self.delivery_method == self.DeliveryMethod.PICKUP
        return True

    @property
    def allowed_transitions(self):
        """Статусы, в которые заказ можно перевести сейчас (единый источник для API и React)."""
        return [status for status in self.Status.values if self.can_move_to(status)]


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, verbose_name="Заказ", on_delete=models.CASCADE, related_name="items"
    )
    drug = models.ForeignKey(
        Drug, verbose_name="Препарат", on_delete=models.PROTECT, related_name="order_items"
    )
    price = models.DecimalField("Цена на момент заказа", max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField("Количество")

    class Meta:
        verbose_name = "позиция заказа"
        verbose_name_plural = "позиции заказа"
        constraints = [
            models.UniqueConstraint(fields=["order", "drug"], name="orderitem_unique_drug_per_order"),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="orderitem_quantity_positive"),
        ]

    def __str__(self):
        return f"{self.drug} × {self.quantity}"

    @property
    def total(self):
        return self.price * self.quantity
