from django.urls import path

from apps.accessibility.views import SettingsView

urlpatterns = [
    path("settings/", SettingsView.as_view(), name="accessibility_settings"),
]
