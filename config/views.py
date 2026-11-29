from django.shortcuts import render

from apps.documents.forms import DocumentUploadForm


def home(request):
    upload_form = None
    if request.user.is_authenticated:
        initial = {}
        preference = getattr(request.user, "preference", None)
        if preference is not None:
            initial["language"] = preference.preferred_language
        upload_form = DocumentUploadForm(user=request.user, initial=initial)
    return render(request, "home.html", {"upload_form": upload_form})
