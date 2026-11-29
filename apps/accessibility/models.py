from django.conf import settings
from django.db import models

from apps.accounts.models import User


class UserPreference(models.Model):
    class FontSize(models.TextChoices):
        SM = "sm", "Küçük"
        MD = "md", "Normal"
        LG = "lg", "Büyük"
        XL = "xl", "Çok büyük"

    class LineSpacing(models.TextChoices):
        COMFORTABLE = "1.5", "1.5"
        LOOSE = "1.8", "1.8"
        DOUBLE = "2.0", "2.0"

    class LetterSpacing(models.TextChoices):
        NORMAL = "normal", "Normal"
        WIDE = "wide", "Geniş"
        WIDER = "wider", "Daha geniş"

    class Language(models.TextChoices):
        TURKISH = "tr", "Türkçe"
        ENGLISH = "en", "İngilizce"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="preference")
    font_size = models.CharField(max_length=8, choices=FontSize.choices, default=FontSize.MD)
    line_spacing = models.CharField(max_length=8, choices=LineSpacing.choices, default=LineSpacing.COMFORTABLE)
    letter_spacing = models.CharField(max_length=16, choices=LetterSpacing.choices, default=LetterSpacing.NORMAL)
    reading_speed = models.DecimalField(max_digits=3, decimal_places=1, default=1.0)
    high_contrast = models.BooleanField(default=False)
    dark_mode = models.BooleanField(default=False)
    preferred_language = models.CharField(max_length=8, choices=Language.choices, default=Language.TURKISH)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Tercihler: {self.user}"

    def clean(self):
        super().clean()
        if self.reading_speed < 0.8 or self.reading_speed > 1.5:
            from django.core.exceptions import ValidationError

            raise ValidationError({"reading_speed": "Okuma hızı 0.8 ile 1.5 arasında olmalıdır."})
