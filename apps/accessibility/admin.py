from django.contrib import admin

from apps.accessibility.models import UserPreference


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "font_size", "dark_mode", "high_contrast", "preferred_language", "updated_at")
    list_filter = ("dark_mode", "high_contrast", "preferred_language")
