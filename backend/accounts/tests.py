from django.test import TestCase
from django.urls import reverse

from .models import User

SIGNUP = {
    "username": "olga", "first_name": "Ольга", "last_name": "Орлова", "email": "olga@example.com",
    "password1": "Abc-12345-xyz", "password2": "Abc-12345-xyz",
}


class AccountTests(TestCase):
    def test_signup_creates_user_and_logs_in(self):
        response = self.client.post(reverse("signup"), SIGNUP, follow=True)
        self.assertContains(response, "Вы зарегистрированы")
        self.assertContains(response, "Выйти (olga)")
        self.assertTrue(User.objects.filter(username="olga").exists())

    def test_signup_shows_errors(self):
        response = self.client.post(reverse("signup"), {**SIGNUP, "password2": "other", "email": "bad"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "text-danger")
        self.assertFalse(User.objects.exists())

    def test_login_and_logout(self):
        User.objects.create_user("anna", password="test-pass-123")
        self.assertTrue(self.client.login(username="anna", password="test-pass-123"))
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)  # выход только через POST
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_cart_survives_login_and_is_cleared_on_logout(self):
        user = User.objects.create_user("anna", password="test-pass-123")
        session = self.client.session
        session["cart"] = {"1": 2}
        session.save()
        self.client.login(username="anna", password="test-pass-123")
        self.assertEqual(self.client.session["cart"], {"1": 2})
        self.client.post(reverse("logout"))
        self.assertIsNone(self.client.session.get("cart"))
        self.assertIsNotNone(user.pk)
