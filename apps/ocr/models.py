from django.db import models

from apps.documents.models import Document


class OCRResult(models.Model):
    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name="ocr_result")
    extracted_text = models.TextField("çıkarılan metin", blank=True)
    content_blocks = models.JSONField("içerik blokları", default=list, blank=True)
    page_count = models.PositiveIntegerField("sayfa sayısı", default=0)
    confidence = models.FloatField("güven", null=True, blank=True)
    processing_summary = models.CharField("işlem özeti", max_length=255, blank=True)
    error_message = models.TextField("hata mesajı", blank=True)
    created_at = models.DateTimeField("oluşturulma", auto_now_add=True)
    updated_at = models.DateTimeField("güncellenme", auto_now=True)

    def __str__(self):
        return f"OCR #{self.document_id}"
