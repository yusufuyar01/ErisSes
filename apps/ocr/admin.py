from django.contrib import admin

from apps.ocr.models import OCRResult


@admin.register(OCRResult)
class OCRResultAdmin(admin.ModelAdmin):
    list_display = ("document", "page_count", "confidence", "updated_at")
    search_fields = ("document__title",)
    readonly_fields = ("created_at", "updated_at")
