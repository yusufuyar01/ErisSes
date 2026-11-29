import shutil
import tempfile
from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

import pymupdf
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test.utils import override_settings
from django.utils import timezone
from PIL import Image

from apps.documents.models import Document
from apps.ocr.services import MESSAGE_PASSWORD
from apps.ocr.services import MESSAGE_TOO_LONG
from apps.ocr.services import MESSAGE_UNREADABLE
from apps.ocr.services import fit_scale
from apps.ocr.services import process_document
from apps.ocr.services import render_zoom

User = get_user_model()
PASSWORD = "Guvenli-Sifre-19"


def save_pdf(text="", pages=1, password=False):
    document = pymupdf.open()
    for index in range(pages):
        page = document.new_page()
        if text:
            page.insert_text((72, 72), f"{text} {index}")
    buffer = BytesIO()
    if password:
        document.save(buffer, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="gizli", owner_pw="gizli-sahip")
    else:
        document.save(buffer)
    document.close()
    return buffer.getvalue()


class OcrServiceTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.settings_override = override_settings(MEDIA_ROOT=self.media)
        self.settings_override.enable()
        self.user = User.objects.create_user("ada", "ada@example.com", PASSWORD)

    def tearDown(self):
        self.settings_override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _document(self, content, name, file_type, language="tr", status=Document.Status.PROCESSING):
        return Document.objects.create(
            user=self.user,
            title="Belge",
            original_filename=name,
            file=SimpleUploadedFile(name, content, content_type="application/octet-stream"),
            file_type=file_type,
            language=language,
            status=status,
        )

    @patch("pytesseract.image_to_string")
    def test_text_pdf_does_not_use_tesseract(self, image_to_string):
        document = self._document(
            save_pdf("Bu cumle metin katmanindan alinacak kadar uzun bir cumledir."),
            "metin.pdf",
            Document.FileType.PDF,
        )
        process_document(document, force=True)
        document.refresh_from_db()
        image_to_string.assert_not_called()
        self.assertEqual(document.status, Document.Status.COMPLETED)
        self.assertIn("metin katmanindan", document.ocr_result.extracted_text)
        self.assertEqual(document.ocr_result.content_blocks[0]["page"], 1)

    @patch("pytesseract.image_to_data")
    @patch("pytesseract.image_to_string", return_value="Taranmis sayfadan gelen yeterince uzun metin.")
    def test_empty_pdf_page_uses_ocr_with_turkish_language(self, image_to_string, image_to_data):
        image_to_data.return_value = {"conf": ["88", "-1"]}
        document = self._document(save_pdf(""), "tarama.pdf", Document.FileType.PDF, language="tr")
        process_document(document, force=True)
        document.refresh_from_db()
        self.assertEqual(image_to_string.call_args.kwargs["lang"], "tur")
        self.assertEqual(document.status, Document.Status.COMPLETED)
        self.assertIn("Taranmis", document.ocr_result.extracted_text)
        self.assertEqual(document.ocr_result.confidence, 88.0)

    def test_bad_password_and_timeout_are_safe_failures(self):
        broken = self._document(b"not-a-pdf", "bozuk.pdf", Document.FileType.PDF)
        process_document(broken, force=True)
        broken.refresh_from_db()
        self.assertEqual(broken.status, Document.Status.FAILED)
        self.assertEqual(broken.ocr_result.error_message, MESSAGE_UNREADABLE)
        self.assertNotIn("Traceback", broken.ocr_result.error_message)

        locked = self._document(save_pdf(password=True), "kilit.pdf", Document.FileType.PDF)
        process_document(locked, force=True)
        locked.refresh_from_db()
        self.assertEqual(locked.ocr_result.error_message, MESSAGE_PASSWORD)

        slow = self._document(save_pdf("Kisa ama anlamli bir metin katmani cumlesi burada."), "yavas.pdf", Document.FileType.PDF)
        with override_settings(OCR_TOTAL_TIMEOUT_SECONDS=0):
            process_document(slow, force=True)
        slow.refresh_from_db()
        self.assertEqual(slow.ocr_result.error_message, MESSAGE_TOO_LONG)

    @patch("pytesseract.image_to_data", return_value={"conf": []})
    @patch("pytesseract.image_to_string", return_value="   ")
    def test_empty_ocr_completes_without_text(self, _string, _data):
        image = Image.new("RGB", (40, 20), "white")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        document = self._document(buffer.getvalue(), "bos.png", Document.FileType.PNG, language="en")
        process_document(document, force=True)
        document.refresh_from_db()
        self.assertEqual(_string.call_args.kwargs["lang"], "eng")
        self.assertEqual(document.status, Document.Status.COMPLETED)
        self.assertEqual(document.ocr_result.extracted_text, "")

    def test_stale_processing_is_cleared_before_a_new_upload(self):
        stale = self._document(save_pdf(""), "eski.pdf", Document.FileType.PDF)
        Document.objects.filter(pk=stale.pk).update(updated_at=timezone.now() - timedelta(seconds=181))
        from apps.documents.services import create_document

        uploaded = SimpleUploadedFile(
            "yeni.pdf",
            save_pdf("Yeni belgenin metin katmani yeterince uzun bir cumledir."),
            content_type="application/pdf",
        )
        created = create_document(self.user, uploaded, "Yeni", "tr")
        stale.refresh_from_db()
        self.assertEqual(stale.status, Document.Status.FAILED)
        self.assertIn("yarıda kaldı", stale.ocr_result.error_message)
        self.assertEqual(created.status, Document.Status.COMPLETED)

    def test_large_page_zoom_stays_within_pixel_budget(self):
        zoom = render_zoom(2000, 2000)
        base = 200 / 72
        width = 2000 * base * zoom
        height = 2000 * base * zoom
        self.assertLessEqual(width * height, 8_000_000 + 1)
        self.assertLessEqual(max(width, height), 3000 + 1)
        self.assertLessEqual(fit_scale(100, 100, 8_000_000, 3000), 1)
