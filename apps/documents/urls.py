from django.urls import path

from apps.documents.views import DocumentDeleteView
from apps.documents.views import DocumentFileView
from apps.documents.views import DocumentListView
from apps.documents.views import DocumentRetryView
from apps.documents.views import DocumentUploadView

urlpatterns = [
    path("", DocumentListView.as_view(), name="document_list"),
    path("upload/", DocumentUploadView.as_view(), name="document_upload"),
    path("<int:pk>/delete/", DocumentDeleteView.as_view(), name="document_delete"),
    path("<int:pk>/retry/", DocumentRetryView.as_view(), name="document_retry"),
    path("<int:pk>/file/", DocumentFileView.as_view(), name="document_file"),
]
