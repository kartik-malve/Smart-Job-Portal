from django import forms
from core.forms import PortalForm

class RecruiterProfileForm(PortalForm):
    full_name = forms.CharField(max_length=120)
    phone = forms.RegexField(r"^[0-9+\-\s]{7,15}$", required=False, error_messages={"invalid": "Enter a valid phone number."})
    designation = forms.CharField(max_length=100, required=False)
