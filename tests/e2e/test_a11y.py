import os
import unittest
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from playwright.sync_api import sync_playwright

User = get_user_model()
PASSWORD = "Guvenli-Sifre-19"
AXE_PATH = Path(__file__).parent / "vendor" / "axe.min.js"


def serious_violations(page):
    page.add_script_tag(path=str(AXE_PATH))
    result = page.evaluate("() => axe.run()")
    return [item for item in result["violations"] if item["impact"] in {"serious", "critical"}]


@unittest.skipUnless(AXE_PATH.exists(), "axe.min.js yok")
class AccessibilityScanTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")
        super().setUpClass()

    def test_public_and_reader_pages(self):
        user = User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.client.login(username="ada", password=PASSWORD)
        session_cookie = self.client.cookies["sessionid"]
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.goto(self.live_server_url + "/")
            self.assertEqual(serious_violations(page), [])
            page.goto(self.live_server_url + "/accounts/login/")
            self.assertEqual(serious_violations(page), [])
            page.context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": session_cookie.value,
                        "url": self.live_server_url,
                    }
                ]
            )
            page.goto(self.live_server_url + "/accessibility/settings/")
            self.assertEqual(serious_violations(page), [])
            browser.close()
        self.assertTrue(user.pk)
