from django.urls import path

from apps.reader.views import ReaderView

urlpatterns = [
    path("<int:pk>/", ReaderView.as_view(), name="reader"),
]
