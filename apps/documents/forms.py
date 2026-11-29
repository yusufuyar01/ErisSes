from django import forms

from apps.documents.models import Document
from apps.documents.validators import validate_upload


class DocumentUploadForm(forms.Form):
    title = forms.CharField(
        label="Belge başlığı",
        max_length=200,
        required=False,
        help_text="Boş bırakırsanız dosya adı kullanılır.",
    )
    language = forms.ChoiceField(
        label="Belge dili",
        choices=Document.Language.choices,
        initial=Document.Language.TURKISH,
    )
    file = forms.FileField(
        label="Dosya",
        help_text="PDF, JPG veya PNG. En fazla 10 MB ve 20 sayfa.",
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["file"].widget.attrs.update(
            {
                "accept": ".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg",
                "aria-describedby": "id_file-help",
            }
        )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        self.metadata = validate_upload(uploaded)
        return uploaded

    def clean_language(self):
        language = self.cleaned_data["language"]
        if self.user and hasattr(self.user, "preference"):
            return language or self.user.preference.preferred_language
        return language
