from decimal import Decimal

from django import forms

from apps.accessibility.models import UserPreference


class PreferenceForm(forms.ModelForm):
    reading_speed = forms.DecimalField(
        label="Varsayılan okuma hızı",
        min_value=Decimal("0.8"),
        max_value=Decimal("1.5"),
        decimal_places=1,
        widget=forms.NumberInput(attrs={"step": "0.1", "min": "0.8", "max": "1.5"}),
    )

    class Meta:
        model = UserPreference
        fields = (
            "font_size",
            "line_spacing",
            "letter_spacing",
            "high_contrast",
            "dark_mode",
            "reading_speed",
            "preferred_language",
        )
        labels = {
            "font_size": "Yazı boyutu",
            "line_spacing": "Satır aralığı",
            "letter_spacing": "Harf aralığı",
            "high_contrast": "Yüksek kontrast",
            "dark_mode": "Koyu tema",
            "preferred_language": "Tercih edilen dil",
        }
        widgets = {
            "font_size": forms.RadioSelect,
            "line_spacing": forms.RadioSelect,
            "letter_spacing": forms.RadioSelect,
        }
