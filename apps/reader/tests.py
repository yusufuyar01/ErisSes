import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse

from apps.documents.models import Document
from apps.ocr.models import OCRResult

User = get_user_model()
PASSWORD = "Guvenli-Sifre-19"


class ReaderTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.settings_override = override_settings(MEDIA_ROOT=self.media)
        self.settings_override.enable()
        self.owner = User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.other = User.objects.create_user("bora", "bora@example.com", PASSWORD)
        self.document = Document.objects.create(
            user=self.owner,
            title="Okuma",
            original_filename="okuma.pdf",
            file=SimpleUploadedFile("okuma.pdf", b"%PDF-1.4", content_type="application/pdf"),
            file_type=Document.FileType.PDF,
            language=Document.Language.TURKISH,
            status=Document.Status.COMPLETED,
        )
        OCRResult.objects.create(
            document=self.document,
            extracted_text="Baslik\n\nParagraf metni",
            content_blocks=[
                {"type": "heading", "text": "Baslik", "page": 2},
                {"type": "paragraph", "text": "Paragraf metni", "page": 2},
            ],
            page_count=2,
            processing_summary="1 sayfa metin katmanından alındı.",
        )
        self.client.login(username="ada", password=PASSWORD)

    def tearDown(self):
        self.settings_override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def test_reader_sets_last_read_and_hides_other_users(self):
        response = self.client.get(reverse("reader", kwargs={"pk": self.document.pk}))
        self.assertContains(response, "Baslik")
        self.assertContains(response, 'data-block')
        self.document.refresh_from_db()
        self.assertIsNotNone(self.document.last_read_at)
        self.client.logout()
        self.client.login(username="bora", password=PASSWORD)
        hidden = self.client.get(reverse("reader", kwargs={"pk": self.document.pk}))
        self.assertEqual(hidden.status_code, 404)

    def test_edit_keeps_heading_and_page_and_escapes_html(self):
        response = self.client.post(
            reverse("reader", kwargs={"pk": self.document.pk}),
            {
                "block_count": "2",
                "block_0": "<script>alert(1)</script>",
                "block_1": "",
            },
        )
        self.assertRedirects(response, reverse("reader", kwargs={"pk": self.document.pk}))
        result = OCRResult.objects.get(document=self.document)
        self.assertEqual(len(result.content_blocks), 1)
        self.assertEqual(result.content_blocks[0]["type"], "heading")
        self.assertEqual(result.content_blocks[0]["page"], 2)
        self.assertIn("<script>", result.extracted_text)
        page = self.client.get(reverse("reader", kwargs={"pk": self.document.pk}))
        self.assertNotContains(page, "<script>alert")
        self.assertContains(page, "&lt;script&gt;")

    def test_block_count_mismatch_is_rejected(self):
        response = self.client.post(
            reverse("reader", kwargs={"pk": self.document.pk}),
            {"block_count": "1", "block_0": "Yeni"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(OCRResult.objects.get(document=self.document).content_blocks[0]["text"], "Baslik")

    def test_empty_result_creates_one_paragraph(self):
        empty = Document.objects.create(
            user=self.owner,
            title="Bos",
            original_filename="bos.pdf",
            file=SimpleUploadedFile("bos.pdf", b"%PDF-1.4", content_type="application/pdf"),
            file_type=Document.FileType.PDF,
            language=Document.Language.TURKISH,
            status=Document.Status.COMPLETED,
        )
        OCRResult.objects.create(document=empty, extracted_text="", content_blocks=[], page_count=1)
        response = self.client.post(
            reverse("reader", kwargs={"pk": empty.pk}),
            {"full_text": "Elle yazilan paragraf"},
        )
        self.assertRedirects(response, reverse("reader", kwargs={"pk": empty.pk}))
        result = OCRResult.objects.get(document=empty)
        self.assertEqual(result.content_blocks, [{"type": "paragraph", "text": "Elle yazilan paragraf", "page": 1}])
