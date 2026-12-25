from django import forms
from django.core.exceptions import ValidationError
from core.forms import PortalForm
from core.utils import validate_resume_file

class UploadForm(PortalForm):
    file = forms.FileField(label="Resume (PDF or DOCX, max 5 MB)")
    def clean_file(self):
        f = self.cleaned_data["file"]
        self.ext = validate_resume_file(f)
        return f

class ReviewForm(PortalForm):
    name = forms.CharField(max_length=120, required=False)
    email = forms.EmailField(required=False)
    phone = forms.CharField(max_length=20, required=False)
    education = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False, help_text="One entry per line")
    skills = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False, help_text="Comma separated")
    experience = forms.CharField(widget=forms.Textarea(attrs={"rows": 4}), required=False, help_text="One entry per line")
    projects = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False, help_text="One entry per line")
    certifications = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False, help_text="One entry per line")
    add_to_profile = forms.BooleanField(required=False, label="Also add these skills and certifications to my profile")
