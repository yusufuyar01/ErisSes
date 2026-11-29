from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import FormView

from apps.accessibility.forms import PreferenceForm
from apps.accessibility.models import UserPreference


class SettingsView(LoginRequiredMixin, FormView):
    form_class = PreferenceForm
    template_name = "accessibility/settings.html"
    success_url = reverse_lazy("accessibility_settings")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        preference, _created = UserPreference.objects.get_or_create(user=self.request.user)
        kwargs["instance"] = preference
        return kwargs

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Erişilebilirlik ayarları kaydedildi.")
        return super().form_valid(form)
