from django import forms
from core.forms import PortalForm
from core.utils import validate_image_file

EDU_LEVELS = [("", "Select..."), ("diploma", "Diploma"), ("bachelor", "Bachelor's"), ("master", "Master's (MCA/M.Tech/MBA...)"), ("phd", "Doctorate")]
TA = lambda rows, ph="": forms.Textarea(attrs={"rows": rows, "placeholder": ph})

class ProfileForm(PortalForm):
    full_name = forms.CharField(max_length=120)
    phone = forms.RegexField(r"^[0-9+\-\s]{7,15}$", required=False, error_messages={"invalid": "Enter a valid phone number."})
    photo = forms.FileField(required=False, label="Profile photograph")
    location = forms.CharField(max_length=120, required=False)
    objective = forms.CharField(widget=TA(3), max_length=1500, required=False, label="Career objective")
    highest_education = forms.ChoiceField(choices=EDU_LEVELS, required=False)
    college_name = forms.CharField(max_length=150, required=False)
    graduation_year = forms.RegexField(r"^(19|20)\d{2}$", required=False, error_messages={"invalid": "Enter a 4-digit year."})
    education = forms.CharField(widget=TA(3, "MCA | ABC College | 2026"), required=False, help_text="One per line: degree | college | year")
    skills = forms.CharField(widget=TA(2, "python, django, mongodb"), required=False, label="Technical skills", help_text="Comma separated")
    soft_skills = forms.CharField(widget=TA(2, "communication, teamwork"), required=False, help_text="Comma separated")
    experience_years = forms.FloatField(min_value=0, max_value=50, required=False, label="Total experience (years)")
    experience = forms.CharField(widget=TA(3, "Developer | Acme | 2 years | Built APIs"), required=False, label="Work experience", help_text="One per line: title | company | duration | description")
    internships = forms.CharField(widget=TA(2, "Intern | Acme | 3 months | Built a dashboard"), required=False, label="Internship experience", help_text="Same format as work experience")
    certifications = forms.CharField(widget=TA(2), required=False, help_text="One per line")
    projects = forms.CharField(widget=TA(3, "Job Portal | Django + MongoDB recruitment app"), required=False, help_text="One per line: name | description")
    linkedin = forms.URLField(required=False)
    github = forms.URLField(required=False)
    portfolio = forms.URLField(required=False, label="Portfolio URL")

    def clean_photo(self):
        f = self.cleaned_data.get("photo")
        if f:
            self.photo_ext = validate_image_file(f)
        return f
