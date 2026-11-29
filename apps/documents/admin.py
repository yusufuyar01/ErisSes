from django.contrib import admin

from apps.documents.models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "file_type", "language", "status", "created_at")
    list_filter = ("status", "file_type", "language")
    search_fields = ("title", "user__username")
    readonly_fields = ("created_at", "updated_at", "last_read_at")
