from django.apps import AppConfig


class AccessibilityConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accessibility"
    label = "accessibility"
    verbose_name = "Erişilebilirlik"

    def ready(self):
        from apps.accessibility import signals  # noqa: F401
