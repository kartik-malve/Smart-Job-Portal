import re
from django import forms
from core.forms import PortalForm
from .models import User

def validate_strong_password(pw):
    if len(pw) < 8 or not re.search(r"[A-Z]", pw) or not re.search(r"[a-z]", pw) or not re.search(r"\d", pw):
        raise forms.ValidationError("Password must be 8+ characters with upper-case, lower-case and a digit.")

class RegisterForm(PortalForm):
    full_name = forms.CharField(max_length=120, min_length=2)
    email = forms.EmailField()
    phone = forms.RegexField(r"^[0-9+\-\s]{7,15}$", required=False, error_messages={"invalid": "Enter a valid phone number."})
    password = forms.CharField(widget=forms.PasswordInput, validators=[validate_strong_password])
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    company_name = forms.CharField(max_length=150, required=False, label="Company name")

    def __init__(self, *a, role="candidate", **kw):
        super().__init__(*a, **kw)
        self.role = role
        if role != "recruiter":
            del self.fields["company_name"]
        else:
            self.fields["company_name"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects(email=email).first():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        d = super().clean()
        if d.get("password") and d.get("password") != d.get("confirm_password"):
            self.add_error("confirm_password", "Passwords do not match.")
        return d

class LoginForm(PortalForm):
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)

class ForgotForm(PortalForm):
    email = forms.EmailField()

class ResetForm(PortalForm):
    password = forms.CharField(widget=forms.PasswordInput, validators=[validate_strong_password], label="New password")
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        d = super().clean()
        if d.get("password") != d.get("confirm_password"):
            self.add_error("confirm_password", "Passwords do not match.")
        return d
