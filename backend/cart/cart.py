from dataclasses import dataclass
from decimal import Decimal

from catalog.models import Drug

CART_SESSION_KEY = "cart"


@dataclass
class CartLine:
    drug: Drug
    quantity: int

    @property
    def total(self):
        return self.drug.price * self.quantity


def prescription_lines(lines):
    """Строки корзины с рецептурными препаратами."""
    return [line for line in lines if line.drug.requires_prescription]


class Cart:
    """Корзина покупателя. Хранится в сессии в виде {"id препарата": количество}."""

    def __init__(self, request):
        self.session = request.session
        self.items = self.session.get(CART_SESSION_KEY, {})

    def get_quantity(self, drug):
        return self.items.get(str(drug.pk), 0)

    def add(self, drug, quantity=1, replace=False):
        """Добавляет препарат, но не больше остатка. Возвращает итоговое количество."""
        key = str(drug.pk)
        if not replace:
            quantity += self.get_quantity(drug)
        quantity = min(quantity, drug.stock)
        if quantity > 0:
            self.items[key] = quantity
        else:
            self.items.pop(key, None)
        self.save()
        return quantity

    def remove(self, drug):
        self.items.pop(str(drug.pk), None)
        self.save()

    def clear(self):
        self.items = {}
        self.save()

    def save(self):
        self.session[CART_SESSION_KEY] = self.items
        self.session.modified = True

    def lines(self):
        drugs = (
            Drug.objects.filter(pk__in=self.items.keys(), is_active=True)
            .select_related("substance")
            .order_by("name", "pk")
        )
        return [CartLine(drug, self.items[str(drug.pk)]) for drug in drugs]

    def __len__(self):
        return sum(self.items.values())
