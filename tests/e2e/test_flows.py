import os

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse
from playwright.sync_api import expect
from playwright.sync_api import sync_playwright

PASSWORD = "Guvenli-Sifre-19"


class ReaderFlowTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")
        super().setUpClass()

    def test_register_and_reach_upload_with_keyboard(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.goto(self.live_server_url + reverse("register"))
            page.locator("#id_username").fill("ada")
            page.locator("#id_email").fill("ada@example.com")
            page.locator("#id_password1").fill(PASSWORD)
            page.locator("#id_password2").fill(PASSWORD)
            page.get_by_role("button", name="Kayıt ol").click()
            expect(page).to_have_url(self.live_server_url + reverse("dashboard"))
            page.keyboard.press("Tab")
            page.goto(self.live_server_url + reverse("accessibility_settings"))
            page.locator("input[name=font_size][value=xl]").check()
            page.get_by_role("button", name="Ayarları kaydet").click()
            expect(page.locator("html")).to_have_attribute("data-font-size", "xl")
            page.goto(self.live_server_url + "/")
            expect(page.locator("html")).to_have_attribute("data-font-size", "xl")
            browser.close()
