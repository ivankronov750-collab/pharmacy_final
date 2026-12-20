import io
import shutil
import tempfile
from decimal import Decimal

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from accounts.models import User
from accounts.permissions import MANAGERS_GROUP
from catalog.models import ActiveSubstance, Category, Drug
from favorites.models import Favorite, Notification
from orders.models import Order, OrderItem, PickupPoint

MANAGER_ORDERS = "/api/manager/orders/"
MANAGER_PRODUCTS = "/api/manager/products/"


def png_file(name="photo.png"):
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "green").save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class StaffTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Обезболивающие", slug="pain")
        cls.substance = ActiveSubstance.objects.create(name="Ибупрофен", slug="ibuprofen")
        cls.drug = Drug.objects.create(
            category=cls.category, substance=cls.substance, name="Нурофен", slug="nurofen",
            price=Decimal("200"), stock=5,
        )
        cls.empty = Drug.objects.create(
            category=cls.category, substance=cls.substance, name="Пустой", slug="empty",
            price=Decimal("90"), stock=0,
        )
        cls.hidden = Drug.objects.create(
            category=cls.category, substance=cls.substance, name="Скрытый", slug="hidden",
            price=Decimal("10"), stock=1, is_active=False,
        )
        cls.point = PickupPoint.objects.create(name="Аптека 1", address="Адрес", working_hours="9-21")
        cls.buyer = User.objects.create_user("anna", password="test-pass-123")
        cls.other = User.objects.create_user("boris", password="test-pass-123")
        cls.manager = User.objects.create_user("manager", password="test-pass-123")
        cls.manager.groups.add(Group.objects.get_or_create(name=MANAGERS_GROUP)[0])
        cls.admin = User.objects.create_superuser("root", password="test-pass-123")

    def make_order(self, user=None, delivery=True, status=Order.Status.NEW):
        order = Order.objects.create(
            user=user or self.buyer,
            status=status,
            full_name="Анна",
            phone="1",
            delivery_method="delivery" if delivery else "pickup",
            address="Адрес" if delivery else "",
            pickup_point=None if delivery else self.point,
        )
        OrderItem.objects.create(order=order, drug=self.drug, price=self.drug.price, quantity=2)
        Drug.objects.filter(pk=self.drug.pk).update(stock=3)
        return order


class RolesTests(StaffTestCase):
    def test_anonymous_gets_401_on_staff_api(self):
        for url in (MANAGER_ORDERS, MANAGER_PRODUCTS, "/api/manager/substances/"):
            self.assertEqual(self.client.get(url).status_code, 401, url)

    def test_buyer_gets_403_on_staff_api(self):
        self.client.force_authenticate(self.buyer)
        for url in (MANAGER_ORDERS, MANAGER_PRODUCTS, "/api/manager/substances/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 403, url)
        self.assertIn("сотрудникам", response.data["detail"])

    def test_manager_and_superuser_have_access(self):
        for user in (self.manager, self.admin):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(MANAGER_ORDERS).status_code, 200)
            self.assertEqual(self.client.get(MANAGER_PRODUCTS).status_code, 200)

    def test_me_reports_role(self):
        self.client.force_authenticate(self.buyer)
        me = self.client.get("/api/auth/me/").data
        self.assertEqual((me["role"], me["is_manager"]), ("buyer", False))
        self.client.force_authenticate(self.manager)
        me = self.client.get("/api/auth/me/").data
        self.assertEqual((me["role"], me["is_manager"]), ("manager", True))


class ManagerOrdersTests(StaffTestCase):
    def test_list_with_status_filter(self):
        self.make_order()
        self.make_order(user=self.other, status=Order.Status.CONFIRMED)
        self.client.force_authenticate(self.manager)
        everything = self.client.get(MANAGER_ORDERS)
        self.assertEqual(everything.data["count"], 2)
        confirmed = self.client.get(MANAGER_ORDERS, {"status": "confirmed"})
        self.assertEqual([o["customer"] for o in confirmed.data["results"]], ["boris"])
        self.assertEqual(self.client.get(MANAGER_ORDERS, {"status": "oops"}).status_code, 400)

    def test_valid_transition_and_allowed_transitions(self):
        order = self.make_order()
        self.client.force_authenticate(self.manager)
        listed = self.client.get(f"{MANAGER_ORDERS}{order.pk}/")
        self.assertEqual(listed.data["allowed_transitions"], ["confirmed", "cancelled"])
        response = self.client.post(f"{MANAGER_ORDERS}{order.pk}/status/", {"status": "confirmed"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "confirmed")
        # доставка: «Передан в доставку» можно, «Готов к выдаче» (самовывоз) — нельзя
        self.assertEqual(response.data["allowed_transitions"], ["shipped", "cancelled"])

    def test_invalid_transition_is_400_and_changes_nothing(self):
        order = self.make_order()
        self.client.force_authenticate(self.manager)
        response = self.client.post(f"{MANAGER_ORDERS}{order.pk}/status/", {"status": "done"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("перейти нельзя", response.data["detail"])
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.NEW)

    def test_delivery_method_rule_for_ready(self):
        order = self.make_order(status=Order.Status.CONFIRMED)
        self.client.force_authenticate(self.manager)
        response = self.client.post(f"{MANAGER_ORDERS}{order.pk}/status/", {"status": "ready"})
        self.assertEqual(response.status_code, 400)
        pickup = self.make_order(delivery=False, status=Order.Status.CONFIRMED)
        response = self.client.post(f"{MANAGER_ORDERS}{pickup.pk}/status/", {"status": "ready"})
        self.assertEqual(response.status_code, 200)

    def test_unknown_status_is_400(self):
        order = self.make_order()
        self.client.force_authenticate(self.manager)
        response = self.client.post(f"{MANAGER_ORDERS}{order.pk}/status/", {"status": "bogus"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.data)

    def test_buyer_cannot_change_status(self):
        order = self.make_order()
        self.client.force_authenticate(self.buyer)
        response = self.client.post(f"{MANAGER_ORDERS}{order.pk}/status/", {"status": "confirmed"})
        self.assertEqual(response.status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.NEW)

    def test_manager_cancel_returns_stock(self):
        order = self.make_order()
        self.client.force_authenticate(self.manager)
        response = self.client.post(f"{MANAGER_ORDERS}{order.pk}/status/", {"status": "cancelled"})
        self.assertEqual(response.status_code, 200)
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.stock, 5)


class ManagerProductsTests(StaffTestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)
        self.client.force_authenticate(self.manager)

    def new_product(self, **extra):
        data = {
            "name": "Новый препарат",
            "category": self.category.pk,
            "substance": self.substance.pk,
            "release_form": "tablets",
            "dosage": "100 мг",
            "price": "150.00",
            "stock": 7,
        }
        data.update(extra)
        return data

    def test_create_with_photo_multipart_and_generated_slug(self):
        response = self.client.post(
            MANAGER_PRODUCTS, self.new_product(image=png_file()), format="multipart"
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["slug"], "novyy-preparat")
        self.assertTrue(response.data["image"].endswith(".png"))
        drug = Drug.objects.get(pk=response.data["id"])
        self.assertTrue(drug.image.name.startswith("drugs/"))
        # новый препарат сразу виден на витрине
        public = self.client.get("/api/catalog/products/", {"search": "новый"})
        self.assertEqual(public.data["count"], 1)

    def test_slug_is_made_unique(self):
        first = self.client.post(MANAGER_PRODUCTS, self.new_product(), format="json")
        second = self.client.post(MANAGER_PRODUCTS, self.new_product(), format="json")
        self.assertEqual(first.data["slug"], "novyy-preparat")
        self.assertEqual(second.data["slug"], "novyy-preparat-2")

    def test_validation_errors_use_drf_format(self):
        response = self.client.post(
            MANAGER_PRODUCTS, self.new_product(name="", price="0"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)
        self.assertIn("price", response.data)
        response = self.client.post(
            MANAGER_PRODUCTS, self.new_product(slug="nurofen"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("slug", response.data)

    def test_partial_update_and_no_delete(self):
        url = f"{MANAGER_PRODUCTS}{self.drug.pk}/"
        response = self.client.patch(url, {"price": "250.00"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.price, Decimal("250.00"))
        self.assertEqual(self.client.delete(url).status_code, 405)

    def test_hidden_products_visible_only_to_staff(self):
        listed = self.client.get(MANAGER_PRODUCTS, {"hidden": "1"})
        self.assertEqual([p["name"] for p in listed.data["results"]], ["Скрытый"])
        public = self.client.get("/api/catalog/products/")
        self.assertNotIn("Скрытый", [p["title"] for p in public.data["results"]])

    def test_buyer_cannot_create_or_update(self):
        self.client.force_authenticate(self.buyer)
        self.assertEqual(
            self.client.post(MANAGER_PRODUCTS, self.new_product(), format="json").status_code, 403
        )
        url = f"{MANAGER_PRODUCTS}{self.drug.pk}/"
        self.assertEqual(self.client.patch(url, {"price": "1"}, format="json").status_code, 403)
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.price, Decimal("200.00"))

    def test_restock_from_zero_notifies_those_who_favorited(self):
        Favorite.objects.create(user=self.buyer, drug=self.empty)
        url = f"{MANAGER_PRODUCTS}{self.empty.pk}/"
        response = self.client.patch(url, {"stock": 12}, format="json")
        self.assertEqual(response.status_code, 200)
        notification = Notification.objects.get()
        self.assertEqual(notification.user, self.buyer)
        self.assertEqual(notification.drug, self.empty)
        self.assertIn("снова в наличии", notification.text)
        # остаток уже положительный: следующее изменение уведомлений не создаёт
        self.client.patch(url, {"stock": 20}, format="json")
        self.assertEqual(Notification.objects.count(), 1)
