from django import forms
from django import template

register = template.Library()


@register.inclusion_tag("components/field.html")
def form_field(field):
    widget = field.field.widget
    described_by = []
    if field.help_text:
        described_by.append(f"{field.id_for_label}-help")
    if field.errors:
        described_by.append(f"{field.id_for_label}-error")
        widget.attrs["aria-invalid"] = "true"
    if described_by:
        widget.attrs["aria-describedby"] = " ".join(described_by)
    if not isinstance(widget, (forms.RadioSelect, forms.CheckboxInput, forms.CheckboxSelectMultiple)):
        css = widget.attrs.get("class", "")
        if "form-control" not in css and "form-select" not in css:
            widget.attrs["class"] = f"{css} form-control".strip()
    return {"field": field}
