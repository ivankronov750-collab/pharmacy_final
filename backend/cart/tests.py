from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from catalog.models import ActiveSubstance, Category, Drug


class CartTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Обезболивающие", slug="pain")
        substance = ActiveSubstance.objects.create(name="Ибупрофен", slug="ibuprofen")
        cls.drug = Drug.objects.create(
            category=category, substance=substance, name="Ибупрофен", slug="ibu",
            price=Decimal("200"), stock=5,
        )
        cls.empty = Drug.objects.create(
            category=category, substance=substance, name="Нет в наличии", slug="empty",
            price=Decimal("100"), stock=0,
        )

    def add(self, drug, quantity, **extra):
        return self.client.post(reverse("cart:add", args=[drug.pk]), {"quantity": quantity, **extra})

    def test_quantity_is_limited_by_stock(self):
        self.add(self.drug, 3)
        response = self.client.post(reverse("cart:add", args=[self.drug.pk]), {"quantity": 3}, follow=True)
        self.assertEqual(self.client.session["cart"], {str(self.drug.pk): 5})
        self.assertContains(response, "На складе только 5 шт.")

    def test_out_of_stock_drug_cannot_be_added(self):
        response = self.client.post(reverse("cart:add", args=[self.empty.pk]), {"quantity": 1}, follow=True)
        self.assertContains(response, "нет в наличии")
        self.assertFalse(self.client.session.get("cart"))

    def test_adding_by_get_is_not_allowed(self):
        self.assertEqual(self.client.get(reverse("cart:add", args=[self.drug.pk])).status_code, 405)

    def test_invalid_quantity_gives_message_not_error(self):
        for value in ("0", "-1", "abc", "100"):
            response = self.client.post(reverse("cart:add", args=[self.drug.pk]), {"quantity": value}, follow=True)
            self.assertContains(response, "от 1 до 99", msg_prefix=value)

    def test_replace_and_remove(self):
        self.add(self.drug, 4)
        self.add(self.drug, 2, replace="True")
        self.assertEqual(self.client.session["cart"], {str(self.drug.pk): 2})
        self.client.post(reverse("cart:remove", args=[self.drug.pk]))
        self.assertEqual(self.client.session["cart"], {})
