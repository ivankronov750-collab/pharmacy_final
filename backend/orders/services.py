from django.db import transaction
from django.db.models import F

from catalog.models import Drug

from .models import Order, OrderItem


class OrderError(Exception):
    """Ошибка операции с заказом. Текст исключения показывается пользователю."""


class OutOfStockError(OrderError):
    """Препарата на складе меньше, чем в корзине, или он снят с продажи."""


class PrescriptionDeliveryError(OrderError):
    """Рецептурные препараты нельзя заказать с доставкой."""


class InvalidTransitionError(OrderError):
    """Недопустимый переход статуса заказа."""


@transaction.atomic
def place_order(user, order_data, cart_lines):
    """Создаёт заказ из строк корзины и списывает препараты со склада.

    order_data — словарь полей заказа (способ получения, пункт выдачи, получатель, телефон,
    адрес, комментарий). Его собирает и форма сайта (cleaned_data), и сериализатор API:
    сервис не зависит от того, откуда пришёл заказ.

    Всё выполняется в одной транзакции: если что-то не так (не хватает препарата,
    нарушено правило про рецептурные препараты, сбой при записи), не сохранится
    ни заказ, ни его позиции, ни изменения остатков.
    """
    if not cart_lines:
        raise OrderError("Корзина пуста.")
    # Заново читаем препараты из БД с блокировкой строк: остаток и цена могли измениться,
    # пока покупатель заполнял форму, а два покупателя не должны купить последнюю упаковку.
    drugs = Drug.objects.select_for_update().in_bulk([line.drug.pk for line in cart_lines])
    order = Order(**order_data)

    if order.delivery_method == Order.DeliveryMethod.DELIVERY and any(
        drug.requires_prescription for drug in drugs.values()
    ):
        raise PrescriptionDeliveryError(
            "Рецептурные препараты нельзя заказать с доставкой: выберите самовывоз из пункта выдачи."
        )

    problems = []
    for line in cart_lines:
        drug = drugs.get(line.drug.pk)
        if drug is None or not drug.is_active:
            problems.append(f"«{line.drug.name}» снят с продажи.")
        elif drug.stock < line.quantity:
            problems.append(
                f"«{drug.name}»: на складе {drug.stock} шт., а в корзине {line.quantity}."
            )
    if problems:
        raise OutOfStockError(" ".join(problems))

    order.user = user
    order.save()
    for line in cart_lines:
        drug = drugs[line.drug.pk]
        # Цена копируется в позицию: потом цена препарата изменится, а заказ — нет.
        OrderItem.objects.create(order=order, drug=drug, price=drug.price, quantity=line.quantity)
        Drug.objects.filter(pk=drug.pk).update(stock=F("stock") - line.quantity)
    return order


def _return_stock(order):
    items = list(order.items.all())
    drugs = Drug.objects.select_for_update().in_bulk([item.drug_id for item in items])
    for item in items:
        drug = drugs[item.drug_id]
        drug.stock += item.quantity
        # Именно save(), а не update(F(...)): save() замечает пополнение с 0 и
        # отправляет сигнал, по которому избранное создаёт уведомления.
        drug.save(update_fields=["stock", "updated_at"])


def _apply_status(locked_order, new_status):
    if new_status == Order.Status.CANCELLED:
        _return_stock(locked_order)
    locked_order.status = new_status
    locked_order.save(update_fields=["status", "updated_at"])


@transaction.atomic
def cancel_order(order):
    """Отмена заказа покупателем: только новый заказ, препараты возвращаются на склад."""
    locked = Order.objects.select_for_update().get(pk=order.pk)
    if not locked.can_be_cancelled:
        raise InvalidTransitionError(
            f"Заказ в статусе «{locked.get_status_display()}» отменить нельзя."
        )
    _apply_status(locked, Order.Status.CANCELLED)
    order.status = locked.status


@transaction.atomic
def change_status(order, new_status):
    """Перевод заказа менеджером по допустимым переходам (см. Order.TRANSITIONS)."""
    locked = Order.objects.select_for_update().get(pk=order.pk)
    if not locked.can_move_to(new_status):
        raise InvalidTransitionError(
            f"Заказ №{locked.pk}: из статуса «{locked.get_status_display()}» "
            f"в «{Order.Status(new_status).label}» перейти нельзя."
        )
    _apply_status(locked, new_status)
    order.status = locked.status
