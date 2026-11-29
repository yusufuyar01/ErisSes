import shutil
import tempfile
from io import BytesIO

import pymupdf
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import TestCase
from django.test.utils import override_settings
from django.urls import reverse
from PIL import Image

from apps.documents.models import Document
from apps.documents.services import SystemBusy
from apps.documents.services import UserDocumentBusy
from apps.documents.services import create_document
from apps.documents.validators import validate_upload

User = get_user_model()
PASSWORD = "Guvenli-Sifre-19"


def png_bytes(width=8, height=8, color=(20, 40, 60)):
    image = Image.new("RGB", (width, height), color)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def jpg_bytes():
    image = Image.new("RGB", (8, 8), (200, 10, 10))
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def pdf_bytes(pages=1, text="Bu metin dosya dogrulama icin yeterince uzundur."):
    document = pymupdf.open()
    for index in range(pages):
        page = document.new_page()
        if text:
            page.insert_text((72, 72), f"{text} {index}")
    buffer = BytesIO()
    document.save(buffer)
    document.close()
    return buffer.getvalue()


def encrypted_pdf_bytes():
    document = pymupdf.open()
    document.new_page()
    buffer = BytesIO()
    document.save(
        buffer,
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="gizli",
        owner_pw="gizli-sahip",
    )
    document.close()
    return buffer.getvalue()


class UploadValidationTests(TestCase):
    def test_accepts_pdf_jpg_and_png(self):
        samples = (
            ("not.pdf", pdf_bytes(), "application/pdf", "pdf"),
            ("foto.jpg", jpg_bytes(), "image/jpeg", "jpg"),
            ("foto.png", png_bytes(), "image/png", "png"),
        )
        for name, content, content_type, file_type in samples:
            uploaded = SimpleUploadedFile(name, content, content_type=content_type)
            metadata = validate_upload(uploaded)
            self.assertEqual(metadata["file_type"], file_type)

    def test_rejects_html_svg_and_oversize_files(self):
        html = SimpleUploadedFile("not.html", b"<html></html>", content_type="text/html")
        svg = SimpleUploadedFile("not.svg", b"<svg></svg>", content_type="image/svg+xml")
        fake = SimpleUploadedFile("not.pdf", b"<html></html>", content_type="application/pdf")
        huge = SimpleUploadedFile("buyuk.pdf", b"%PDF" + b"a" * (10 * 1024 * 1024), content_type="application/pdf")
        for uploaded in (html, svg, fake, huge):
            with self.assertRaises(ValidationError):
                validate_upload(uploaded)

    def test_rejects_too_many_pages_password_and_huge_image(self):
        many = SimpleUploadedFile("uzun.pdf", pdf_bytes(pages=21, text=""), content_type="application/pdf")
        locked = SimpleUploadedFile("kilit.pdf", encrypted_pdf_bytes(), content_type="application/pdf")
        with self.assertRaises(ValidationError):
            validate_upload(many)
        with self.assertRaises(ValidationError):
            validate_upload(locked)
        with override_settings(PILLOW_MAX_IMAGE_PIXELS=10):
            big = SimpleUploadedFile("buyuk.png", png_bytes(20, 20), content_type="image/png")
            with self.assertRaises(ValidationError):
                validate_upload(big)


class DocumentAccessTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.settings_override = override_settings(MEDIA_ROOT=self.media)
        self.settings_override.enable()
        self.owner = User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.other = User.objects.create_user("bora", "bora@example.com", PASSWORD)
        self.document = Document.objects.create(
            user=self.owner,
            title="Deneme",
            original_filename="deneme.pdf",
            file=SimpleUploadedFile("deneme.pdf", pdf_bytes(), content_type="application/pdf"),
            file_type=Document.FileType.PDF,
            language=Document.Language.TURKISH,
            status=Document.Status.COMPLETED,
        )

    def tearDown(self):
        self.settings_override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def test_other_user_gets_404_for_reader_file_and_delete(self):
        self.client.login(username="bora", password=PASSWORD)
        for name in ("reader", "document_file", "document_delete"):
            response = self.client.get(reverse(name, kwargs={"pk": self.document.pk}))
            self.assertEqual(response.status_code, 404)

    def test_get_does_not_delete(self):
        self.client.login(username="ada", password=PASSWORD)
        response = self.client.get(reverse("document_delete", kwargs={"pk": self.document.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Document.objects.filter(pk=self.document.pk).exists())

    def test_delete_paths_remove_file_only_after_commit(self):
        storage = self.document.file.storage
        name = self.document.file.name
        other = Document.objects.create(
            user=self.other,
            title="Baska",
            original_filename="baska.pdf",
            file=SimpleUploadedFile("baska.pdf", pdf_bytes(), content_type="application/pdf"),
            file_type=Document.FileType.PDF,
            language=Document.Language.TURKISH,
            status=Document.Status.COMPLETED,
        )
        other_name = other.file.name
        document_pk = self.document.pk

        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            try:
                with transaction.atomic():
                    self.document.delete()
                    raise RuntimeError("geri al")
            except RuntimeError:
                pass
        self.assertEqual(list(callbacks), [])
        self.assertTrue(storage.exists(name))
        self.assertTrue(Document.objects.filter(pk=document_pk).exists())

        restored = Document.objects.get(pk=document_pk)
        with self.captureOnCommitCallbacks(execute=True):
            restored.delete()
        self.assertFalse(storage.exists(name))

        queryset_name = other.file.name
        queryset_storage = other.file.storage
        with self.captureOnCommitCallbacks(execute=True):
            Document.objects.filter(pk=other.pk).delete()
        self.assertFalse(queryset_storage.exists(queryset_name))

        cascade = Document.objects.create(
            user=self.owner,
            title="Cascade",
            original_filename="cascade.pdf",
            file=SimpleUploadedFile("cascade.pdf", pdf_bytes(), content_type="application/pdf"),
            file_type=Document.FileType.PDF,
            language=Document.Language.TURKISH,
            status=Document.Status.COMPLETED,
        )
        cascade_name = cascade.file.name
        cascade_storage = cascade.file.storage
        with self.captureOnCommitCallbacks(execute=True):
            self.owner.delete()
        self.assertFalse(cascade_storage.exists(cascade_name))
        self.assertTrue(User.objects.filter(pk=self.other.pk).exists())
        self.assertFalse(Document.objects.filter(pk=cascade.pk).exists())
        self.assertNotEqual(other_name, cascade_name)


class CapacityTests(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.settings_override = override_settings(MEDIA_ROOT=self.media)
        self.settings_override.enable()
        self.owner = User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.other = User.objects.create_user("bora", "bora@example.com", PASSWORD)

    def tearDown(self):
        self.settings_override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _processing(self, user):
        return Document.objects.create(
            user=user,
            title="Isleniyor",
            original_filename="isleniyor.pdf",
            file=SimpleUploadedFile("isleniyor.pdf", pdf_bytes(), content_type="application/pdf"),
            file_type=Document.FileType.PDF,
            language=Document.Language.TURKISH,
            status=Document.Status.PROCESSING,
        )

    def test_same_user_and_other_user_are_rejected_while_one_job_runs(self):
        self._processing(self.owner)
        upload = SimpleUploadedFile("yeni.pdf", pdf_bytes(), content_type="application/pdf")
        with self.assertRaises(UserDocumentBusy):
            create_document(self.owner, upload, "Yeni", "tr")
        upload = SimpleUploadedFile("baska.pdf", pdf_bytes(), content_type="application/pdf")
        with self.assertRaises(SystemBusy):
            create_document(self.other, upload, "Baska", "tr")
