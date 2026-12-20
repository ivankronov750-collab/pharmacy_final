from decimal import Decimal

from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import ActiveSubstance, Category, Drug

from .models import Order, OrderItem, PickupPoint

CATALOG = "/api/catalog/products/"
ORDERS = "/api/orders/"


class ApiTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Обезболивающие", slug="pain")
        cls.other_category = Category.objects.create(name="Витамины", slug="vitamins")
        cls.substance = ActiveSubstance.objects.create(name="Ибупрофен", slug="ibuprofen")
        cls.drug = cls.make("Нурофен", "nurofen", "200", 5, description="От головной боли")
        cls.cheap = cls.make("Парацетамол", "paracetamol", "50", 3, category=cls.other_category)
        cls.hidden = cls.make("Скрытый", "hidden", "10", 1, is_active=False)
        cls.rx = cls.make("Амоксициллин", "amoxicillin", "300", 4, requires_prescription=True)
        cls.point = PickupPoint.objects.create(
            name="Аптека 1", address="Новосибирск, Красный пр., 1", working_hours="9:00–21:00"
        )
        cls.closed_point = PickupPoint.objects.create(
            name="Закрыта", address="Новосибирск", working_hours="-", is_active=False
        )
        cls.buyer = User.objects.create_user("anna", password="test-pass-123")
        cls.other = User.objects.create_user("boris", password="test-pass-123")

    @classmethod
    def make(cls, name, slug, price, stock, category=None, **extra):
        return Drug.objects.create(
            category=category or cls.category,
            substance=cls.substance,
            name=name,
            slug=slug,
            price=Decimal(price),
            stock=stock,
            **extra,
        )

    def order_data(self, **extra):
        data = {
            "delivery_method": "delivery",
            "full_name": "Анна Смирнова",
            "phone": "+7 913 000-00-00",
            "address": "Новосибирск, ул. Ленина, 1",
            "items": [{"product_id": self.drug.pk, "quantity": 2}],
        }
        data.update(extra)
        return data


class CatalogApiTests(ApiTestCase):
    def test_catalog_is_public_and_hides_inactive(self):
        response = self.client.get(CATALOG)
        self.assertEqual(response.status_code, 200)
        titles = [item["title"] for item in response.data["results"]]
        self.assertEqual(titles, ["Амоксициллин", "Нурофен", "Парацетамол"])
        self.assertEqual(response.data["count"], 3)

    def test_product_fields(self):
        response = self.client.get(f"{CATALOG}{self.drug.pk}/")
        self.assertEqual(response.data["title"], "Нурофен")
        self.assertEqual(response.data["category"], "Обезболивающие")
        self.assertEqual(response.data["price"], 200)
        self.assertIsNone(response.data["image"])
        self.assertEqual(self.client.get(f"{CATALOG}{self.hidden.pk}/").status_code, 404)

    def test_search_ignores_case_in_cyrillic(self):
        response = self.client.get(CATALOG, {"search": "НУРО"})
        self.assertEqual([item["title"] for item in response.data["results"]], ["Нурофен"])
        response = self.client.get(CATALOG, {"search": "головной"})
        self.assertEqual(response.data["count"], 1)

    def test_filters_and_ordering(self):
        response = self.client.get(CATALOG, {"category": "vitamins"})
        self.assertEqual([item["title"] for item in response.data["results"]], ["Парацетамол"])
        Drug.objects.filter(pk=self.rx.pk).update(stock=0)
        response = self.client.get(CATALOG, {"in_stock": "1", "ordering": "-price"})
        self.assertEqual(
            [item["title"] for item in response.data["results"]], ["Нурофен", "Парацетамол"]
        )

    def test_release_form_and_prescription_filters(self):
        response = self.client.get(CATALOG, {"prescription": "1"})
        self.assertEqual([item["title"] for item in response.data["results"]], ["Амоксициллин"])
        response = self.client.get(CATALOG, {"prescription": "0"})
        self.assertEqual(response.data["count"], 2)
        self.make("Сироп", "syrup", "80", 2, release_form="syrup")
        response = self.client.get(CATALOG, {"release_form": "syrup"})
        self.assertEqual([item["title"] for item in response.data["results"]], ["Сироп"])
        self.assertEqual(response.data["results"][0]["release_form_display"], "Сироп")

    def test_pagination_by_eight(self):
        for i in range(8):
            self.make(f"Препарат {i}", f"extra-{i}", "10", 1)
        first = self.client.get(CATALOG)
        second = self.client.get(CATALOG, {"page": 2})
        self.assertEqual(first.data["count"], 11)
        self.assertEqual(len(first.data["results"]), 8)
        self.assertEqual(len(second.data["results"]), 3)
        self.assertEqual(self.client.get(CATALOG, {"page": 9}).status_code, 404)

    def test_categories_and_pickup_points_are_public(self):
        categories = self.client.get("/api/catalog/categories/")
        self.assertEqual([c["slug"] for c in categories.data], ["vitamins", "pain"])
        points = self.client.get("/api/pickup-points/")
        self.assertEqual([p["id"] for p in points.data], [self.point.pk])


class AuthApiTests(ApiTestCase):
    def test_token_and_me(self):
        response = self.client.post(
            "/api/auth/token/", {"username": "anna", "password": "test-pass-123"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.data["username"], "anna")

    def test_wrong_password_is_401(self):
        response = self.client.post("/api/auth/token/", {"username": "anna", "password": "x"})
        self.assertEqual(response.status_code, 401)

    def test_refresh_gives_new_access(self):
        tokens = self.client.post(
            "/api/auth/token/", {"username": "anna", "password": "test-pass-123"}
        ).data
        response = self.client.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]})
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)

    def test_me_requires_token(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_register_creates_user_with_hashed_password(self):
        response = self.client.post(
            "/api/auth/register/",
            {"username": "newbie", "email": "n@example.com", "password": "Str0ng-pass-2026"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="newbie")
        self.assertNotEqual(user.password, "Str0ng-pass-2026")
        self.assertTrue(user.check_password("Str0ng-pass-2026"))

    def test_register_validates_password(self):
        response = self.client.post("/api/auth/register/", {"username": "weak", "password": "123"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
        self.assertFalse(User.objects.filter(username="weak").exists())

    def test_profile_can_be_updated_but_username_cannot(self):
        self.client.force_authenticate(self.buyer)
        response = self.client.patch(
            "/api/auth/me/",
            {"first_name": "Анна", "phone": "+7 900 111-22-33", "username": "hacker"},
        )
        self.assertEqual(response.status_code, 200)
        self.buyer.refresh_from_db()
        self.assertEqual(self.buyer.first_name, "Анна")
        self.assertEqual(self.buyer.phone, "+7 900 111-22-33")
        self.assertEqual(self.buyer.username, "anna")


class OrderApiTests(ApiTestCase):
    def test_orders_require_login(self):
        self.assertEqual(self.client.get(ORDERS).status_code, 401)
        self.assertEqual(self.client.post(ORDERS, self.order_data(), format="json").status_code, 401)

    def test_create_order_uses_server_price_and_decreases_stock(self):
        self.client.force_authenticate(self.buyer)
        data = self.order_data(total_price=1, status="done")
        data["items"] = [{"product_id": self.drug.pk, "quantity": 2, "price": 1}]
        response = self.client.post(ORDERS, data, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total_price"], 400)
        self.assertEqual(response.data["status"], "new")
        self.assertEqual(response.data["items"][0]["price"], 200)
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.stock, 3)
        self.assertEqual(Order.objects.get().user, self.buyer)

    def test_not_enough_stock_is_400_and_creates_nothing(self):
        self.client.force_authenticate(self.buyer)
        data = self.order_data(items=[{"product_id": self.drug.pk, "quantity": 9}])
        response = self.client.post(ORDERS, data, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("на складе 5 шт., а в корзине 9", response.data["detail"])
        self.assertFalse(Order.objects.exists())
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.stock, 5)

    def test_prescription_drug_cannot_be_delivered(self):
        self.client.force_authenticate(self.buyer)
        data = self.order_data(items=[{"product_id": self.rx.pk, "quantity": 1}])
        response = self.client.post(ORDERS, data, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("самовывоз", response.data["detail"])
        self.assertFalse(Order.objects.exists())

    def test_prescription_drug_with_pickup(self):
        self.client.force_authenticate(self.buyer)
        data = self.order_data(
            delivery_method="pickup",
            pickup_point=self.point.pk,
            address="игнорируется",
            items=[{"product_id": self.rx.pk, "quantity": 1}],
        )
        response = self.client.post(ORDERS, data, format="json")
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get()
        self.assertEqual(order.pickup_point, self.point)
        self.assertEqual(order.address, "")
        self.assertEqual(response.data["delivery_method_display"], "Самовывоз из пункта выдачи")

    def test_delivery_needs_address_and_pickup_needs_point(self):
        self.client.force_authenticate(self.buyer)
        response = self.client.post(ORDERS, self.order_data(address=""), format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("address", response.data)
        response = self.client.post(
            ORDERS, self.order_data(delivery_method="pickup"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("pickup_point", response.data)
        response = self.client.post(
            ORDERS,
            self.order_data(delivery_method="pickup", pickup_point=self.closed_point.pk),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_bad_items_are_rejected(self):
        self.client.force_authenticate(self.buyer)
        for items in (
            [],
            [{"product_id": 999999, "quantity": 1}],
            [{"product_id": self.drug.pk, "quantity": 0}],
            [{"product_id": self.drug.pk, "quantity": 1}] * 2,
        ):
            response = self.client.post(ORDERS, self.order_data(items=items), format="json")
            self.assertEqual(response.status_code, 400, items)
        self.assertFalse(Order.objects.exists())

    def test_user_sees_only_own_orders(self):
        mine = Order.objects.create(
            user=self.buyer, full_name="Анна", phone="1", address="Адрес", delivery_method="delivery"
        )
        OrderItem.objects.create(order=mine, drug=self.drug, price=self.drug.price, quantity=1)
        foreign = Order.objects.create(
            user=self.other, full_name="Борис", phone="2", address="Адрес", delivery_method="delivery"
        )
        self.client.force_authenticate(self.buyer)
        response = self.client.get(ORDERS)
        self.assertEqual([order["id"] for order in response.data], [mine.pk])
        self.assertEqual(self.client.get(f"{ORDERS}{foreign.pk}/").status_code, 404)

    def test_orders_cannot_be_changed_or_deleted_via_api(self):
        order = Order.objects.create(
            user=self.buyer, full_name="Анна", phone="1", address="Адрес", delivery_method="delivery"
        )
        self.client.force_authenticate(self.buyer)
        self.assertEqual(self.client.delete(f"{ORDERS}{order.pk}/").status_code, 405)
        self.assertEqual(
            self.client.patch(f"{ORDERS}{order.pk}/", {"status": "done"}, format="json").status_code,
            405,
        )

    def test_cancel_returns_stock_and_is_not_repeatable(self):
        self.client.force_authenticate(self.buyer)
        created = self.client.post(ORDERS, self.order_data(), format="json")
        self.assertTrue(created.data["can_be_cancelled"])
        url = f"{ORDERS}{created.data['id']}/cancel/"
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "cancelled")
        self.assertFalse(response.data["can_be_cancelled"])
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.stock, 5)
        again = self.client.post(url)
        self.assertEqual(again.status_code, 400)
        self.assertIn("отменить нельзя", again.data["detail"])

    def test_cannot_cancel_confirmed_or_foreign_order(self):
        order = Order.objects.create(
            user=self.buyer,
            status=Order.Status.CONFIRMED,
            full_name="Анна",
            phone="1",
            address="Адрес",
            delivery_method="delivery",
        )
        self.client.force_authenticate(self.buyer)
        self.assertEqual(self.client.post(f"{ORDERS}{order.pk}/cancel/").status_code, 400)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(f"{ORDERS}{order.pk}/cancel/").status_code, 404)
