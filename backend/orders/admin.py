from django.contrib import admin, messages

from .models import Order, OrderItem, PickupPoint
from .services import InvalidTransitionError, change_status


@admin.register(PickupPoint)
class PickupPointAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "working_hours", "is_active")
    list_editable = ("is_active",)
    search_fields = ("name", "address")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("drug", "price", "quantity")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "__str__", "user", "full_name", "delivery_method", "status", "created_at", "total_price",
    )
    list_filter = ("status", "delivery_method", "created_at")
    search_fields = ("full_name", "phone", "user__username")
    readonly_fields = ("user", "status", "created_at", "updated_at")
    inlines = [OrderItemInline]
    actions = ["mark_confirmed", "mark_shipped", "mark_ready", "mark_done", "cancel"]

    def get_queryset(self, request):
        return (
            super().get_queryset(request).select_related("user", "pickup_point").prefetch_related("items")
        )

    @admin.display(description="Сумма, ₽")
    def total_price(self, order):
        return order.total_price

    def _move(self, request, queryset, new_status):
        """Переводит выбранные заказы; недопустимые переходы пропускает и сообщает о них."""
        done = skipped = 0
        for order in queryset:
            try:
                change_status(order, new_status)
            except InvalidTransitionError:
                skipped += 1
            else:
                done += 1
        text = f"Изменено заказов: {done}"
        if skipped:
            text += f", пропущено из-за недопустимого перехода: {skipped}"
        self.message_user(request, text, messages.WARNING if skipped else messages.SUCCESS)

    @admin.action(description="Подтвердить")
    def mark_confirmed(self, request, queryset):
        self._move(request, queryset, Order.Status.CONFIRMED)

    @admin.action(description="Передать в доставку (только доставка)")
    def mark_shipped(self, request, queryset):
        self._move(request, queryset, Order.Status.SHIPPED)

    @admin.action(description="Готов к выдаче (только самовывоз)")
    def mark_ready(self, request, queryset):
        self._move(request, queryset, Order.Status.READY)

    @admin.action(description="Отметить выполненными")
    def mark_done(self, request, queryset):
        self._move(request, queryset, Order.Status.DONE)

    @admin.action(description="Отменить и вернуть препараты на склад")
    def cancel(self, request, queryset):
        self._move(request, queryset, Order.Status.CANCELLED)
