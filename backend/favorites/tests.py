from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from catalog.models import ActiveSubstance, Category, Drug
from orders.models import Order, OrderItem
from orders.services import cancel_order

from .models import Favorite, Notification


class FavoritesTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Аллергия", slug="allergy")
        substance = ActiveSubstance.objects.create(name="Лоратадин", slug="loratadine")
        cls.drug = Drug.objects.create(
            category=category, substance=substance, name="Лоратадин", dosage="10 мг",
            slug="loratadine", price=Decimal("175"), stock=0,
        )
        cls.other_drug = Drug.objects.create(
            category=category, substance=substance, name="Цетиризин", slug="cetirizine",
            price=Decimal("195"), stock=10,
        )
        cls.anna = User.objects.create_user("anna", password="test-pass-123")
        cls.boris = User.objects.create_user("boris", password="test-pass-123")
        cls.clara = User.objects.create_user("clara", password="test-pass-123")

    def fresh_drug(self):
        """Препарат, прочитанный из БД, как в обычном запросе (менеджер открывает его в admin panel)."""
        return Drug.objects.get(pk=self.drug.pk)

    def restock(self, stock):
        drug = self.fresh_drug()
        drug.stock = stock
        drug.save()


class FavoriteTests(FavoritesTestCase):
    def test_add_and_remove_by_post(self):
        self.client.force_login(self.anna)
        self.client.post(reverse("favorites:add", args=[self.drug.pk]))
        self.assertTrue(Favorite.objects.filter(user=self.anna, drug=self.drug).exists())
        self.client.post(reverse("favorites:remove", args=[self.drug.pk]))
        self.assertFalse(Favorite.objects.exists())

    def test_adding_twice_does_not_duplicate(self):
        self.client.force_login(self.anna)
        for _ in range(2):
            response = self.client.post(reverse("favorites:add", args=[self.drug.pk]), follow=True)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(Favorite.objects.count(), 1)

    def test_pair_user_drug_is_unique_in_database(self):
        Favorite.objects.create(user=self.anna, drug=self.drug)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Favorite.objects.create(user=self.anna, drug=self.drug)

    def test_changing_favorites_requires_post_and_login(self):
        url = reverse("favorites:add", args=[self.drug.pk])
        self.assertRedirects(self.client.post(url), f"{reverse('login')}?next={url}")
        self.client.force_login(self.anna)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_favorites_page_shows_only_own_drugs(self):
        Favorite.objects.create(user=self.anna, drug=self.drug)
        Favorite.objects.create(user=self.boris, drug=self.other_drug)
        self.client.force_login(self.anna)
        response = self.client.get(reverse("favorites:list"))
        self.assertContains(response, "Лоратадин")
        self.assertNotContains(response, "Цетиризин")

    def test_catalog_marks_favorite_cards(self):
        Favorite.objects.create(user=self.anna, drug=self.drug)
        self.client.force_login(self.anna)
        response = self.client.get(reverse("catalog:drug_list"))
        self.assertContains(response, "Убрать из избранного", count=1)
        self.assertContains(response, 'title="В избранное"', count=1)

    def test_next_parameter_cannot_redirect_to_foreign_site(self):
        self.client.force_login(self.anna)
        response = self.client.post(
            reverse("favorites:add", args=[self.drug.pk]), {"next": "https://evil.example/"}
        )
        self.assertRedirects(response, self.drug.get_absolute_url())


class RestockNotificationTests(FavoritesTestCase):
    """Ключевое правило модуля: остаток вырос с 0 — уведомляем тех, у кого препарат в избранном."""

    def setUp(self):
        Favorite.objects.create(user=self.anna, drug=self.drug)
        Favorite.objects.create(user=self.boris, drug=self.drug)
        Favorite.objects.create(user=self.clara, drug=self.other_drug)

    def test_restock_notifies_everyone_who_has_drug_in_favorites(self):
        self.restock(7)
        self.assertEqual(set(Notification.objects.values_list("user__username", flat=True)),
                         {"anna", "boris"})
        notification = Notification.objects.get(user=self.anna)
        self.assertIn("снова в наличии", notification.text)
        self.assertIn("Лоратадин", notification.text)
        self.assertEqual(notification.link, self.drug.get_absolute_url())
        self.assertFalse(notification.is_read)

    def test_no_notification_if_stock_was_not_empty(self):
        self.restock(3)
        Notification.objects.all().delete()
        self.restock(10)
        self.assertFalse(Notification.objects.exists())

    def test_no_notification_while_stock_is_still_zero_or_repeated_save(self):
        self.restock(0)
        self.assertFalse(Notification.objects.exists())
        drug = self.fresh_drug()
        drug.stock = 4
        drug.save()
        drug.save()  # повторное сохранение того же объекта не должно дублировать уведомления
        self.assertEqual(Notification.objects.filter(user=self.anna).count(), 1)

    def test_no_notification_for_hidden_drug(self):
        drug = self.fresh_drug()
        drug.is_active, drug.stock = False, 5
        drug.save()
        self.assertFalse(Notification.objects.exists())

    def test_cancelled_order_that_returns_stock_from_zero_also_notifies(self):
        order = Order.objects.create(user=self.clara, full_name="К", phone="1", address="Адрес")
        OrderItem.objects.create(order=order, drug=self.drug, price=self.drug.price, quantity=2)
        cancel_order(order)  # заказ вернул 2 шт. на пустой склад
        self.assertEqual(self.fresh_drug().stock, 2)
        self.assertEqual(Notification.objects.filter(user=self.anna).count(), 1)

    def test_manager_restocks_drug_in_admin_list(self):
        group = Group.objects.create(name="Менеджеры")
        group.permissions.add(*Permission.objects.filter(codename__in=["view_drug", "change_drug"]))
        manager = User.objects.create_user("manager", password="test-pass-123", is_staff=True)
        manager.groups.add(group)
        self.client.force_login(manager)
        response = self.client.post(reverse("admin:catalog_drug_changelist"), {
            "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "1",
            "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000",
            "form-0-id": self.drug.pk, "form-0-price": "175.00",
            "form-0-stock": "12", "form-0-is_active": "on",
            "_save": "Сохранить",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.fresh_drug().stock, 12)
        self.assertEqual(Notification.objects.filter(user__in=[self.anna, self.boris]).count(), 2)


class NotificationPageTests(FavoritesTestCase):
    def setUp(self):
        self.first = Notification.objects.create(user=self.anna, text="Первое", link="/")
        self.second = Notification.objects.create(user=self.anna, text="Второе")
        self.foreign = Notification.objects.create(user=self.boris, text="Чужое")

    def test_unread_counter_in_header(self):
        self.client.force_login(self.anna)
        self.assertContains(self.client.get(reverse("catalog:drug_list")), 'badge bg-danger">2<')

    def test_page_shows_only_own_notifications(self):
        self.client.force_login(self.anna)
        response = self.client.get(reverse("favorites:notifications"))
        self.assertContains(response, "Первое")
        self.assertNotContains(response, "Чужое")

    def test_mark_as_read_updates_counter(self):
        self.client.force_login(self.anna)
        self.client.post(reverse("favorites:notification_read", args=[self.first.pk]))
        self.first.refresh_from_db()
        self.assertTrue(self.first.is_read)
        self.assertContains(self.client.get(reverse("catalog:drug_list")), 'badge bg-danger">1<')

    def test_mark_all_as_read(self):
        self.client.force_login(self.anna)
        self.client.post(reverse("favorites:notifications_read_all"))
        self.assertFalse(Notification.objects.filter(user=self.anna, is_read=False).exists())
        self.assertFalse(Notification.objects.get(pk=self.foreign.pk).is_read)

    def test_foreign_notification_cannot_be_marked(self):
        self.client.force_login(self.anna)
        response = self.client.post(reverse("favorites:notification_read", args=[self.foreign.pk]))
        self.assertEqual(response.status_code, 404)
        self.foreign.refresh_from_db()
        self.assertFalse(self.foreign.is_read)

    def test_notifications_require_login(self):
        url = reverse("favorites:notifications")
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
