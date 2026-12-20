from decimal import Decimal

from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import ActiveSubstance, Category, Drug

from .models import Favorite, Notification


class FavoritesApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Обезболивающие", slug="pain")
        substance = ActiveSubstance.objects.create(name="Ибупрофен", slug="ibuprofen")
        cls.drug = Drug.objects.create(
            category=category, substance=substance, name="Нурофен", slug="nurofen",
            price=Decimal("200"), stock=5,
        )
        cls.hidden = Drug.objects.create(
            category=category, substance=substance, name="Скрытый", slug="hidden",
            price=Decimal("10"), stock=1, is_active=False,
        )
        cls.anna = User.objects.create_user("anna", password="test-pass-123")
        cls.boris = User.objects.create_user("boris", password="test-pass-123")

    def test_everything_requires_login(self):
        for url in ("/api/favorites/", "/api/notifications/", "/api/notifications/unread-count/"):
            self.assertEqual(self.client.get(url).status_code, 401, url)
        self.assertEqual(self.client.put(f"/api/favorites/{self.drug.pk}/").status_code, 401)

    def test_add_is_idempotent_and_remove_too(self):
        self.client.force_authenticate(self.anna)
        url = f"/api/favorites/{self.drug.pk}/"
        self.assertEqual(self.client.put(url).status_code, 201)
        self.assertEqual(self.client.put(url).status_code, 200)
        self.assertEqual(Favorite.objects.count(), 1)
        listed = self.client.get("/api/favorites/")
        self.assertEqual([p["title"] for p in listed.data], ["Нурофен"])
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get("/api/favorites/").data, [])

    def test_unknown_or_hidden_drug_is_404(self):
        self.client.force_authenticate(self.anna)
        self.assertEqual(self.client.put(f"/api/favorites/{self.hidden.pk}/").status_code, 404)
        self.assertEqual(self.client.put("/api/favorites/999999/").status_code, 404)

    def test_favorites_are_private(self):
        Favorite.objects.create(user=self.boris, drug=self.drug)
        self.client.force_authenticate(self.anna)
        self.assertEqual(self.client.get("/api/favorites/").data, [])

    def test_notifications_unread_count_and_read(self):
        mine = Notification.objects.create(user=self.anna, text="Первое", drug=self.drug)
        Notification.objects.create(user=self.anna, text="Второе")
        foreign = Notification.objects.create(user=self.boris, text="Чужое")
        self.client.force_authenticate(self.anna)
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data, {"count": 2})
        listed = self.client.get("/api/notifications/")
        self.assertEqual(listed.data["count"], 2)
        self.assertEqual(listed.data["results"][1]["product_id"], self.drug.pk)
        response = self.client.post(f"/api/notifications/{mine.pk}/read/")
        self.assertTrue(response.data["is_read"])
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data, {"count": 1})
        self.assertEqual(self.client.post(f"/api/notifications/{foreign.pk}/read/").status_code, 404)

    def test_read_all_touches_only_own(self):
        Notification.objects.create(user=self.anna, text="A1")
        Notification.objects.create(user=self.anna, text="A2")
        Notification.objects.create(user=self.boris, text="B1")
        self.client.force_authenticate(self.anna)
        self.assertEqual(self.client.post("/api/notifications/read-all/").data, {"updated": 2})
        self.assertEqual(self.client.get("/api/notifications/unread-count/").data, {"count": 0})
        self.assertEqual(Notification.objects.filter(is_read=False).count(), 1)
