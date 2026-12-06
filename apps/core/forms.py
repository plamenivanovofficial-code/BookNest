from django import forms


class StyledFormMixin:
    """Same CSS classes everywhere, and locks whatever is in ``disabled_fields``."""

    disabled_fields = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in self.disabled_fields:
            if name in self.fields:
                self.fields[name].disabled = True
                self.fields[name].required = False
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)):
                continue
            widget.attrs.setdefault("class", "input")
