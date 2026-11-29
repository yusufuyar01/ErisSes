from django.apps import AppConfig


class OcrConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.ocr"
    label = "ocr"
    verbose_name = "Metin çıkarma"

    def ready(self):
        import os
        from pathlib import Path

        from django.conf import settings

        command = settings.TESSERACT_CMD
        if command:
            import pytesseract

            pytesseract.pytesseract.tesseract_cmd = command
        if settings.TESSDATA_DIR:
            os.environ["TESSDATA_PREFIX"] = str(Path(settings.TESSDATA_DIR)) + os.sep
