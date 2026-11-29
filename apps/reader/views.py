from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.shortcuts import redirect
from django.utils import timezone
from django.views.generic import TemplateView

from apps.documents.models import Document
from apps.ocr.services import update_extracted_text
from apps.reader.forms import TextCorrectionForm


class ReaderView(LoginRequiredMixin, TemplateView):
    template_name = "reader/reader.html"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.document = get_object_or_404(Document, pk=kwargs["pk"], user=request.user)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        Document.objects.filter(pk=self.document.pk).update(last_read_at=timezone.now())
        self.document.last_read_at = timezone.now()
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        result = getattr(self.document, "ocr_result", None)
        blocks = list(result.content_blocks) if result else []
        form = context.get("form") or TextCorrectionForm(blocks)
        pages = self._pages(blocks)
        for page in pages:
            for block in page["blocks"]:
                field_name = f"block_{block['index']}"
                if field_name in form.fields:
                    block["field"] = form[field_name]
        context.update(
            {
                "document": self.document,
                "result": result,
                "blocks": blocks,
                "pages": pages,
                "form": form,
                "reading_speed": self._reading_speed(),
                "speech_language": "tr-TR" if self.document.language == "tr" else "en-US",
            }
        )
        return context

    def _pages(self, blocks):
        pages = []
        for index, block in enumerate(blocks):
            page_number = block.get("page") or 1
            if not pages or pages[-1]["number"] != page_number:
                pages.append({"number": page_number, "blocks": []})
            pages[-1]["blocks"].append(
                {
                    "index": index,
                    "type": block.get("type") or "paragraph",
                    "text": block.get("text") or "",
                    "page": page_number,
                }
            )
        return pages

    def _reading_speed(self):
        preference = getattr(self.request.user, "preference", None)
        if preference is None:
            return "1.0"
        return str(preference.reading_speed)

    def post(self, request, *args, **kwargs):
        result = getattr(self.document, "ocr_result", None)
        blocks = list(result.content_blocks) if result else []
        form = TextCorrectionForm(blocks, request.POST)
        if form.is_valid():
            update_extracted_text(self.document, form.blocks_for_save())
            messages.success(request, "Metin kaydedildi.")
            return redirect("reader", pk=self.document.pk)
        context = self.get_context_data(form=form)
        return self.render_to_response(context)
