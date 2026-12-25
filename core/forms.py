from django import forms

class BootstrapMixin:
    """Adds Bootstrap 5 classes to every widget."""
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in self.fields.values():
            w = f.widget
            cls = "form-select" if isinstance(w, forms.Select) else \
                  "form-check-input" if isinstance(w, forms.CheckboxInput) else "form-control"
            w.attrs["class"] = (w.attrs.get("class", "") + " " + cls).strip()

class PortalForm(BootstrapMixin, forms.Form):
    pass
