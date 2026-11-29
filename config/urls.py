from django.contrib import admin
from django.urls import include, path

from apps.accounts.views import DashboardView
from config.views import home

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home, name="home"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("accounts/", include("apps.accounts.urls")),
    path("documents/", include("apps.documents.urls")),
    path("reader/", include("apps.reader.urls")),
    path("accessibility/", include("apps.accessibility.urls")),
]

admin.site.site_header = "ErişSes yönetimi"
admin.site.site_title = "ErişSes"
admin.site.index_title = "Yönetim"
