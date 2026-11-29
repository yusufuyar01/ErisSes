from django import forms

from apps.ocr.services import MAX_TEXT_LENGTH


class TextCorrectionForm(forms.Form):
    def __init__(self, blocks, *args, **kwargs):
        self.source_blocks = blocks or []
        super().__init__(*args, **kwargs)
        if not self.source_blocks:
            self.fields["full_text"] = forms.CharField(
                label="Metin",
                required=False,
                widget=forms.Textarea(attrs={"rows": 12}),
            )
            return
        self.fields["block_count"] = forms.IntegerField(
            widget=forms.HiddenInput,
            initial=len(self.source_blocks),
        )
        for index, block in enumerate(self.source_blocks):
            label = "Başlık" if block.get("type") == "heading" else "Paragraf"
            self.fields[f"block_{index}"] = forms.CharField(
                label=label,
                required=False,
                initial=block.get("text", ""),
                widget=forms.Textarea(attrs={"rows": 3}),
            )

    def clean(self):
        cleaned = super().clean()
        if not self.source_blocks:
            text = cleaned.get("full_text") or ""
            if len(text) > MAX_TEXT_LENGTH:
                raise forms.ValidationError("Metin çok uzun.")
            return cleaned
        count = cleaned.get("block_count")
        if count != len(self.source_blocks):
            raise forms.ValidationError("Metin yapısı değişti. Sayfayı yenileyip yeniden deneyin.")
        total = 0
        for index in range(len(self.source_blocks)):
            total += len(cleaned.get(f"block_{index}") or "")
        if total > MAX_TEXT_LENGTH:
            raise forms.ValidationError("Metin çok uzun.")
        return cleaned

    def blocks_for_save(self):
        if not self.source_blocks:
            text = (self.cleaned_data.get("full_text") or "").strip()
            if not text:
                return []
            return [{"type": "paragraph", "text": text, "page": 1}]
        updated = []
        for index, block in enumerate(self.source_blocks):
            updated.append(
                {
                    "type": block.get("type", "paragraph"),
                    "text": self.cleaned_data.get(f"block_{index}") or "",
                    "page": block.get("page") or 1,
                }
            )
        return updated
