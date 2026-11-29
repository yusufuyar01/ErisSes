from django.conf import settings
from django.test.runner import DiscoverRunner


class ProjectTestRunner(DiscoverRunner):
    """Varsayılan suite uygulama testlerini çalıştırır.

    Playwright senaryoları `manage.py test tests.e2e` ile ayrıca çalışır.
    """

    def build_suite(self, test_labels=None, **kwargs):
        if not test_labels:
            test_labels = [app for app in settings.INSTALLED_APPS if app.startswith("apps.")]
        return super().build_suite(test_labels, **kwargs)
