from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = "Guvenli-Sifre-19"


class UserModelTests(TestCase):
    def test_email_is_required_and_normalized(self):
        with self.assertRaises(ValueError):
            User.objects.create_user("ada", "", PASSWORD)
        user = User.objects.create_user("ada", "Ada@Example.com", PASSWORD)
        self.assertEqual(user.email, "ada@example.com")

    def test_duplicate_email_is_rejected_case_insensitively(self):
        User.objects.create_user("ada", "ada@example.com", PASSWORD)
        with self.assertRaises(IntegrityError):
            User.objects.create_user("veli", "Ada@Example.com", PASSWORD)

    def test_preference_is_created_with_user(self):
        user = User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.assertTrue(user.preference.pk)


class AccountFlowTests(TestCase):
    def test_register_login_and_profile_keeps_own_email(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "ada",
                "email": "Ada@Example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(User.objects.get(username="ada").email, "ada@example.com")

        self.client.logout()
        logged_in = self.client.login(username="Ada@Example.com", password=PASSWORD)
        self.assertTrue(logged_in)

        response = self.client.post(
            reverse("profile"),
            {"first_name": "Ada", "last_name": "Yılmaz", "email": "ADA@example.com"},
        )
        self.assertRedirects(response, reverse("profile"))
        self.assertEqual(User.objects.get(username="ada").email, "ada@example.com")

    def test_register_rejects_bad_passwords_and_duplicate_email(self):
        User.objects.create_user("ada", "ada@example.com", PASSWORD)
        short = self.client.post(
            reverse("register"),
            {
                "username": "veli",
                "email": "veli@example.com",
                "password1": "123",
                "password2": "123",
            },
        )
        self.assertEqual(short.status_code, 200)
        mismatch = self.client.post(
            reverse("register"),
            {
                "username": "veli",
                "email": "veli@example.com",
                "password1": PASSWORD,
                "password2": PASSWORD + "x",
            },
        )
        self.assertEqual(mismatch.status_code, 200)
        duplicate = self.client.post(
            reverse("register"),
            {
                "username": "veli",
                "email": "ADA@example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertEqual(duplicate.status_code, 200)
        self.assertFalse(User.objects.filter(username="veli").exists())

    def test_register_page_stays_turkish(self):
        response = self.client.get(reverse("register"), HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(response, "Kayıt ol")
        self.assertContains(response, "En fazla 150 karakter")
        self.assertNotContains(response, "Required. 150")

    def test_logout_is_post_only(self):
        User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.client.login(username="ada", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))

    def test_anonymous_users_cannot_open_protected_pages(self):
        for name, kwargs in (
            ("dashboard", {}),
            ("document_list", {}),
            ("document_upload", {}),
            ("reader", {"pk": 1}),
            ("document_delete", {"pk": 1}),
            ("document_file", {"pk": 1}),
            ("accessibility_settings", {}),
            ("profile", {}),
        ):
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("login"), response.url)
