from apps.accessibility.models import UserPreference


def user_preferences(request):
    preference = None
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        preference = getattr(user, "preference", None)
        if preference is None:
            preference, _created = UserPreference.objects.get_or_create(user=user)
    return {
        "preference": preference,
        "theme": "dark" if preference and preference.dark_mode else "light",
        "contrast": "high" if preference and preference.high_contrast else "normal",
        "font_size": preference.font_size if preference else "md",
        "line_spacing": preference.line_spacing if preference else "1.5",
        "letter_spacing": preference.letter_spacing if preference else "normal",
    }
