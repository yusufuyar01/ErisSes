from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import FileResponse
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.views import View
from django.views.generic import FormView
from django.views.generic import ListView
from django.views.generic import TemplateView

from apps.documents.forms import DocumentUploadForm
from apps.documents.models import Document
from apps.documents.services import UploadRejected
from apps.documents.services import create_document
from apps.documents.services import retry_document


def owned_document(user, pk):
    return get_object_or_404(Document, pk=pk, user=user)


class DocumentUploadView(LoginRequiredMixin, FormView):
    form_class = DocumentUploadForm
    template_name = "documents/upload.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        preference = getattr(self.request.user, "preference", None)
        if preference is not None:
            initial["language"] = preference.preferred_language
        return initial

    def form_valid(self, form):
        try:
            document = create_document(
                user=self.request.user,
                uploaded_file=form.cleaned_data["file"],
                title=form.cleaned_data["title"],
                language=form.cleaned_data["language"],
            )
        except UploadRejected as exc:
            form.add_error(None, str(exc))
            return self.form_invalid(form)
        messages.success(self.request, "Belge işlendi.")
        return redirect("reader", pk=document.pk)


class DocumentListView(LoginRequiredMixin, ListView):
    template_name = "documents/list.html"
    context_object_name = "documents"

    def get_queryset(self):
        from apps.documents.services import release_stale_processing

        release_stale_processing()
        return Document.objects.filter(user=self.request.user).select_related("ocr_result")


class DocumentDeleteView(LoginRequiredMixin, TemplateView):
    template_name = "documents/confirm_delete.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.document = owned_document(request.user, kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["document"] = self.document
        return context

    def post(self, request, *args, **kwargs):
        self.document.delete()
        messages.success(request, "Belge silindi.")
        return redirect("document_list")


class DocumentRetryView(LoginRequiredMixin, View):
    def post(self, request, pk):
        document = owned_document(request.user, pk)
        try:
            retry_document(document)
        except UploadRejected as exc:
            messages.error(request, str(exc))
            return redirect("reader", pk=document.pk)
        messages.success(request, "Belge yeniden işlendi.")
        return redirect("reader", pk=document.pk)


class DocumentFileView(LoginRequiredMixin, View):
    def get(self, request, pk):
        document = owned_document(request.user, pk)
        if not document.file:
            raise Http404
        response = FileResponse(document.file.open("rb"), as_attachment=True, filename=document.original_filename)
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        response["Content-Security-Policy"] = "sandbox"
        return response
