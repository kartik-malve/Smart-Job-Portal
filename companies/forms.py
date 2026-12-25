from django import forms
from core.forms import PortalForm
from core.utils import validate_image_file
from .models import COMPANY_SIZES

class CompanyForm(PortalForm):
    name = forms.CharField(max_length=150, label="Company name")
    logo = forms.FileField(required=False)
    industry = forms.CharField(max_length=100, required=False)
    description = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}), max_length=3000, required=False)
    website = forms.URLField(required=False)
    location = forms.CharField(max_length=150, required=False)
    contact_email = forms.EmailField(required=False)
    size = forms.ChoiceField(choices=[(s, s + " employees") for s in COMPANY_SIZES], label="Company size")

    def clean_logo(self):
        f = self.cleaned_data.get("logo")
        if f:
            self.logo_ext = validate_image_file(f)
        return f
