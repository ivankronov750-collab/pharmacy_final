from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from cart.cart import CartLine
from catalog.models import ActiveSubstance, Category, Drug

from .forms import OrderForm
from .models import Order, OrderItem, PickupPoint
from .services import (
    InvalidTransitionError,
    PrescriptionDeliveryError,
    cancel_order,
    change_status,
    place_order,
)

DELIVERY = {
    "delivery_method": "delivery",
    "full_name": "Анна Смирнова",
    "phone": "+7 913 000-00-00",
    "address": "Новосибирск, ул. Ленина, 1",
}


class OrderTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Обезболивающие", slug="pain")
        substance = ActiveSubstance.objects.create(name="Ибупрофен", slug="ibuprofen")
        make = lambda name, slug, price, stock, **extra: Drug.objects.create(  # noqa: E731
            category=category, substance=substance, name=name, slug=slug,
            price=Decimal(price), stock=stock, **extra,
        )
        cls.drug = make("Ибупрофен", "ibuprofen", "200", 5)
        cls.second = make("Парацетамол", "paracetamol", "100", 3)
        cls.rx = make("Амоксициллин", "amoxicillin", "300", 4, requires_prescription=True)
        cls.point = PickupPoint.objects.create(
            name="Аптека 1", address="Новосибирск, Красный пр., 1", working_hours="9:00–21:00"
        )
        cls.buyer = User.objects.create_user("anna", password="test-pass-123")
        cls.other = User.objects.create_user("boris", password="test-pass-123")

    @property
    def pickup(self):
        return {
            "delivery_method": "pickup",
            "pickup_point": self.point.pk,
            "full_name": "Анна Смирнова",
            "phone": "+7 913 000-00-00",
        }

    def add_to_cart(self, drug, quantity):
        return self.client.post(reverse("cart:add", args=[drug.pk]), {"quantity": quantity})

    def checkout(self, data):
        return self.client.post(reverse("orders:checkout"), data)

    def make_order(self, user=None, status=Order.Status.NEW, **extra):
        data = {**DELIVERY, **extra}
        order = Order.objects.create(user=user or self.buyer, status=status, **data)
        OrderItem.objects.create(order=order, drug=self.drug, price=self.drug.price, quantity=2)
        Drug.objects.filter(pk=self.drug.pk).update(stock=3)
        return order


class CheckoutTests(OrderTestCase):
    def test_checkout_requires_login(self):
        self.add_to_cart(self.drug, 1)
        url = reverse("orders:checkout")
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")

    def test_checkout_creates_order_and_decreases_stock(self):
        self.client.force_login(self.buyer)
        self.add_to_cart(self.drug, 2)
        response = self.checkout(DELIVERY)
        order = Order.objects.get(user=self.buyer)
        self.assertRedirects(response, order.get_absolute_url())
        self.assertEqual(order.total_price, Decimal("400"))
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.stock, 3)
        self.assertEqual(self.client.session["cart"], {})

    def test_order_keeps_price_at_purchase_time(self):
        self.client.force_login(self.buyer)
        self.add_to_cart(self.drug, 1)
        self.checkout(DELIVERY)
        Drug.objects.filter(pk=self.drug.pk).update(price=Decimal("999"))
        self.assertEqual(Order.objects.get(user=self.buyer).items.get().price, Decimal("200"))

    def test_not_enough_stock_shows_message_and_creates_nothing(self):
        self.client.force_login(self.buyer)
        self.add_to_cart(self.drug, 4)
        Drug.objects.filter(pk=self.drug.pk).update(stock=2)
        response = self.client.post(reverse("orders:checkout"), DELIVERY, follow=True)
        self.assertRedirects(response, reverse("cart:detail"))
        self.assertContains(response, "на складе 2 шт., а в корзине 4")
        self.assertFalse(Order.objects.exists())
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.stock, 2)
        self.assertEqual(self.client.session["cart"], {str(self.drug.pk): 4})

    def test_failure_inside_transaction_rolls_back_everything(self):
        form = OrderForm(DELIVERY)
        self.assertTrue(form.is_valid())
        lines = [CartLine(self.drug, 2), CartLine(self.second, 1)]
        real_create = OrderItem.objects.create
        calls = []

        def flaky_create(**kwargs):
            calls.append(kwargs)
            if len(calls) == 2:  # сбой на второй позиции, когда первая уже записана
                raise RuntimeError("сбой базы данных")
            return real_create(**kwargs)

        with patch.object(OrderItem.objects, "create", side_effect=flaky_create):
            with self.assertRaises(RuntimeError):
                place_order(self.buyer, form.cleaned_data, lines)
        self.assertFalse(Order.objects.exists())
        self.assertFalse(OrderItem.objects.exists())
        self.drug.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual((self.drug.stock, self.second.stock), (5, 3))

    def test_buyer_cancels_new_order_and_stock_returns(self):
        order = self.make_order()
        self.client.force_login(self.buyer)
        self.client.post(reverse("orders:cancel", args=[order.pk]))
        order.refresh_from_db()
        self.drug.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertEqual(self.drug.stock, 5)

    def test_buyer_cannot_cancel_confirmed_order(self):
        order = self.make_order(status=Order.Status.CONFIRMED)
        self.client.force_login(self.buyer)
        response = self.client.post(reverse("orders:cancel", args=[order.pk]), follow=True)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CONFIRMED)
        self.assertContains(response, "отменить нельзя")
        self.assertNotContains(self.client.get(order.get_absolute_url()), "Отменить заказ")

    def test_foreign_order_is_not_visible(self):
        order = self.make_order()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(order.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.post(reverse("orders:cancel", args=[order.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("orders:list")), f"№{order.pk}")

    def test_delivery_needs_address_and_pickup_needs_point(self):
        self.client.force_login(self.buyer)
        self.add_to_cart(self.drug, 1)
        response = self.checkout({**DELIVERY, "address": ""})
        self.assertContains(response, "Укажите адрес доставки")
        response = self.checkout({**self.pickup, "pickup_point": ""})
        self.assertContains(response, "Выберите пункт выдачи")
        self.assertFalse(Order.objects.exists())


class PrescriptionRuleTests(OrderTestCase):
    """Правило домена: рецептурные препараты можно получить только самовывозом."""

    def test_cart_warns_about_prescription_drug(self):
        self.add_to_cart(self.rx, 1)
        response = self.client.get(reverse("cart:detail"))
        self.assertContains(response, "Доставка для такого заказа недоступна")
        self.assertContains(response, self.rx.name)

    def test_cart_without_prescription_drug_has_no_warning(self):
        self.add_to_cart(self.drug, 1)
        self.assertNotContains(self.client.get(reverse("cart:detail")), "рецептурные препараты")

    def test_checkout_offers_only_pickup_for_prescription_drug(self):
        self.client.force_login(self.buyer)
        self.add_to_cart(self.rx, 1)
        response = self.client.get(reverse("orders:checkout"))
        self.assertTrue(response.context["pickup_only"])
        self.assertEqual([value for value, _ in response.context["form"].fields["delivery_method"].choices],
                         ["pickup"])

    def test_forged_delivery_request_is_rejected(self):
        self.client.force_login(self.buyer)
        self.add_to_cart(self.rx, 1)
        response = self.checkout(DELIVERY)
        self.assertContains(response, "доступен только самовывоз")
        self.assertFalse(Order.objects.exists())

    def test_prescription_drug_can_be_picked_up(self):
        self.client.force_login(self.buyer)
        self.add_to_cart(self.rx, 2)
        self.checkout(self.pickup)
        order = Order.objects.get()
        self.assertEqual(order.delivery_method, Order.DeliveryMethod.PICKUP)
        self.assertEqual(order.pickup_point, self.point)
        self.assertEqual(order.address, "")
        self.rx.refresh_from_db()
        self.assertEqual(self.rx.stock, 2)

    def test_service_rejects_delivery_even_without_form_restriction(self):
        form = OrderForm(DELIVERY)  # форма без pickup_only: проверяет только сервис
        self.assertTrue(form.is_valid())
        lines = [CartLine(self.drug, 1), CartLine(self.rx, 1)]  # рецептурный в смеси с обычным
        with self.assertRaises(PrescriptionDeliveryError):
            place_order(self.buyer, form.cleaned_data, lines)
        self.assertFalse(Order.objects.exists())
        self.drug.refresh_from_db()
        self.assertEqual(self.drug.stock, 5)

    def test_database_rejects_pickup_without_point(self):
        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.create(user=self.buyer, delivery_method="pickup", full_name="А", phone="1")


class OrderStatusTests(OrderTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        group = Group.objects.create(name="Менеджеры")
        group.permissions.add(*Permission.objects.filter(
            codename__in=["view_order", "change_order", "view_orderitem", "view_drug", "change_drug"]
        ))
        cls.manager = User.objects.create_user("manager", password="test-pass-123", is_staff=True)
        cls.manager.groups.add(group)

    def action(self, name, *orders):
        return self.client.post(
            reverse("admin:orders_order_changelist"),
            {"action": name, "_selected_action": [order.pk for order in orders]},
            follow=True,
        )

    def test_transitions_depend_on_status_and_delivery_method(self):
        S = Order.Status
        delivery = self.make_order()
        pickup = self.make_order(delivery_method="pickup", pickup_point=self.point, address="")
        self.assertTrue(delivery.can_move_to(S.CONFIRMED))
        self.assertFalse(delivery.can_move_to(S.DONE))
        delivery.status = pickup.status = S.CONFIRMED
        self.assertTrue(delivery.can_move_to(S.SHIPPED) and not delivery.can_move_to(S.READY))
        self.assertTrue(pickup.can_move_to(S.READY) and not pickup.can_move_to(S.SHIPPED))
        delivery.status = S.DONE
        self.assertFalse(any(delivery.can_move_to(status) for status in S))

    def test_invalid_transition_raises_and_keeps_status(self):
        order = self.make_order()
        with self.assertRaises(InvalidTransitionError):
            change_status(order, Order.Status.DONE)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.NEW)

    def test_manager_moves_order_only_by_allowed_transitions(self):
        order = self.make_order()
        self.client.force_login(self.manager)
        self.assertContains(self.action("mark_done", order), "Изменено заказов: 0")
        self.action("mark_confirmed", order)
        self.assertContains(self.action("mark_ready", order), "Изменено заказов: 0")  # доставка, не самовывоз
        self.action("mark_shipped", order)
        self.action("mark_done", order)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.DONE)

    def test_manager_cancel_returns_stock(self):
        order = self.make_order(status=Order.Status.CONFIRMED)
        self.client.force_login(self.manager)
        self.action("cancel", order)
        order.refresh_from_db()
        self.drug.refresh_from_db()
        self.assertEqual((order.status, self.drug.stock), (Order.Status.CANCELLED, 5))

    def test_admin_access_rights(self):
        order = self.make_order()
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)  # аноним
        self.client.force_login(self.buyer)  # покупатель не персонал
        self.assertEqual(self.client.get(reverse("admin:orders_order_changelist")).status_code, 302)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("admin:orders_order_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:accounts_user_changelist")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:catalog_category_changelist")).status_code, 403)
        change = self.client.get(reverse("admin:orders_order_change", args=[order.pk]))
        self.assertNotContains(change, 'name="status"')  # статус меняется только действиями
