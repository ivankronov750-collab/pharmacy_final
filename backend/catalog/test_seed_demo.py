import tempfile
from io import StringIO

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase, override_settings

from accounts.models import User
from catalog.models import ActiveSubstance, Category, Drug
from orders.models import PickupPoint


class SeedDemoTests(TestCase):
    def test_seed_demo_is_idempotent(self):
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            call_command("seed_demo", stdout=StringIO())
            counts = [model.objects.count() for model in
                      (Drug, Category, ActiveSubstance, PickupPoint, User)]
            call_command("seed_demo", stdout=StringIO())
            self.assertEqual(counts, [model.objects.count() for model in
                                      (Drug, Category, ActiveSubstance, PickupPoint, User)])
        self.assertGreaterEqual(counts[0], 20)
        self.assertTrue(Drug.objects.filter(requires_prescription=True).exists())

    def test_seed_demo_creates_manager_with_limited_rights(self):
        with tempfile.TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            call_command("seed_demo", stdout=StringIO())
        manager = User.objects.get(username="manager")
        self.assertTrue(manager.is_staff and not manager.is_superuser)
        self.assertTrue(manager.groups.filter(name="Менеджеры").exists())
        self.assertTrue(manager.has_perm("orders.change_order"))
        self.assertFalse(manager.has_perm("accounts.view_user"))
        self.assertEqual(Group.objects.get(name="Менеджеры").permissions.count(), 5)
