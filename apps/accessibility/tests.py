from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from pathlib import Path

User = get_user_model()
PASSWORD = "Guvenli-Sifre-19"


class PreferenceTests(TestCase):
    def test_saved_preferences_are_rendered_on_later_requests(self):
        User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.client.login(username="ada", password=PASSWORD)
        response = self.client.post(
            reverse("accessibility_settings"),
            {
                "font_size": "xl",
                "line_spacing": "2.0",
                "letter_spacing": "wider",
                "high_contrast": "on",
                "dark_mode": "on",
                "reading_speed": "1.2",
                "preferred_language": "en",
            },
        )
        self.assertRedirects(response, reverse("accessibility_settings"))
        self.client.logout()
        self.client.login(username="ada", password=PASSWORD)
        page = self.client.get(reverse("home"))
        self.assertContains(page, 'data-bs-theme="dark"')
        self.assertContains(page, 'data-contrast="high"')
        self.assertContains(page, 'data-font-size="xl"')
        self.assertContains(page, 'data-line-spacing="2.0"')
        self.assertContains(page, 'data-letter-spacing="wider"')

    def test_anonymous_page_uses_defaults(self):
        page = self.client.get(reverse("home"))
        self.assertContains(page, 'data-bs-theme="light"')
        self.assertContains(page, 'data-contrast="normal"')
        self.assertContains(page, 'data-font-size="md"')

    def test_line_spacing_below_minimum_is_rejected(self):
        user = User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.client.login(username="ada", password=PASSWORD)
        response = self.client.post(
            reverse("accessibility_settings"),
            {
                "font_size": "md",
                "line_spacing": "1.2",
                "letter_spacing": "normal",
                "reading_speed": "0.5",
                "preferred_language": "tr",
            },
        )
        self.assertEqual(response.status_code, 200)
        user.preference.refresh_from_db()
        self.assertEqual(user.preference.line_spacing, "1.5")
        self.assertEqual(str(user.preference.reading_speed), "1.0")

    def test_focus_style_uses_outline(self):
        page = self.client.get(reverse("home"))
        stylesheet = (Path(settings.BASE_DIR) / "static" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn("outline: 3px solid", stylesheet)
        self.assertIn("forced-colors: active", stylesheet)
        self.assertContains(page, "İçeriğe geç")
