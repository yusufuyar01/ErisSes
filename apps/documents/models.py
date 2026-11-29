import uuid

from django.conf import settings
from django.db import models

from apps.accounts.models import User


def document_upload_path(instance, filename):
    extension = instance.file_type or "bin"
    return f"documents/{instance.user_id}/{uuid.uuid4().hex}.{extension}"


class Document(models.Model):
    class FileType(models.TextChoices):
        PDF = "pdf", "PDF"
        JPG = "jpg", "JPG"
        PNG = "png", "PNG"

    class Language(models.TextChoices):
        TURKISH = "tr", "Türkçe"
        ENGLISH = "en", "İngilizce"

    class Status(models.TextChoices):
        PENDING = "pending", "Bekliyor"
        PROCESSING = "processing", "İşleniyor"
        COMPLETED = "completed", "Hazır"
        FAILED = "failed", "Başarısız"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField("başlık", max_length=200)
    original_filename = models.CharField("özgün dosya adı", max_length=255)
    file = models.FileField("dosya", upload_to=document_upload_path)
    file_type = models.CharField("dosya türü", max_length=8, choices=FileType.choices)
    language = models.CharField("dil", max_length=8, choices=Language.choices, default=Language.TURKISH)
    status = models.CharField(
        "durum",
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    last_read_at = models.DateTimeField("son okunma", null=True, blank=True)
    created_at = models.DateTimeField("oluşturulma", auto_now_add=True)
    updated_at = models.DateTimeField("güncellenme", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return self.title

    @property
    def status_label(self):
        return self.Status(self.status).label
