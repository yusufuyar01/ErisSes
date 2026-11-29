from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


def _normalize_email(email):
    return User.objects.normalize_email(email).strip().lower()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label="E-posta", required=True)
    password1 = forms.CharField(
        label="Şifre",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password2 = forms.CharField(
        label="Şifre tekrarı",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")
        labels = {"username": "Kullanıcı adı"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs["autocomplete"] = "username"
        self.fields["username"].help_text = "En fazla 150 karakter. Harf, rakam ve @/./+/-/_ kullanılabilir."
        self.fields["email"].widget.attrs["autocomplete"] = "email"

    def clean_email(self):
        email = _normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Bu e-posta adresi zaten kayıtlı.")
        return email


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Kullanıcı adı veya e-posta",
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
    )
    password = forms.CharField(
        label="Şifre",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    error_messages = {
        "invalid_login": "Kullanıcı adı, e-posta veya şifre hatalı.",
        "inactive": "Bu hesap etkin değil.",
    }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")
        labels = {
            "first_name": "Ad",
            "last_name": "Soyad",
            "email": "E-posta",
        }

    def clean_email(self):
        email = _normalize_email(self.cleaned_data["email"])
        conflict = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if conflict.exists():
            raise forms.ValidationError("Bu e-posta adresi zaten kayıtlı.")
        return email
