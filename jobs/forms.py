from datetime import date
from django import forms
from core.forms import PortalForm
from core.utils import parse_list
from .models import EMPLOYMENT_TYPES, JOB_STATUS, WORK_MODES

class JobForm(PortalForm):
    title = forms.CharField(max_length=150, min_length=3, label="Job title")
    category = forms.CharField(max_length=60, initial="Software")
    description = forms.CharField(widget=forms.Textarea(attrs={"rows": 5}), max_length=6000, label="Job description")
    responsibilities = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), max_length=4000, required=False)
    required_skills = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), help_text="Comma separated, e.g. python, django, mongodb")
    preferred_skills = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False, help_text="Comma separated")
    qualification = forms.CharField(max_length=150, required=False, help_text="e.g. MCA / B.Tech in Computer Science")
    experience_min = forms.IntegerField(min_value=0, max_value=40, initial=0, label="Minimum experience (years)")
    experience_max = forms.IntegerField(min_value=0, max_value=40, initial=0, required=False, label="Maximum experience (years)")
    employment_type = forms.ChoiceField(choices=EMPLOYMENT_TYPES)
    salary_min = forms.IntegerField(min_value=0, required=False, label="Salary min (INR / year)")
    salary_max = forms.IntegerField(min_value=0, required=False, label="Salary max (INR / year)")
    location = forms.CharField(max_length=120)
    work_mode = forms.ChoiceField(choices=WORK_MODES, label="Remote / Hybrid / On-site")
    deadline = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}), label="Application deadline")
    vacancies = forms.IntegerField(min_value=1, max_value=1000, initial=1)
    status = forms.ChoiceField(choices=JOB_STATUS, initial="open")

    def __init__(self, *a, editing=False, **kw):
        super().__init__(*a, **kw)
        self.editing = editing

    def clean_required_skills(self):
        skills = parse_list(self.cleaned_data["required_skills"])
        if not skills:
            raise forms.ValidationError("Add at least one required skill.")
        return skills

    def clean_preferred_skills(self):
        return parse_list(self.cleaned_data.get("preferred_skills", ""))

    def clean(self):
        d = super().clean()
        smin, smax = d.get("salary_min") or 0, d.get("salary_max") or 0
        if smax and smax < smin:
            self.add_error("salary_max", "Maximum salary cannot be lower than minimum salary.")
        emin, emax = d.get("experience_min") or 0, d.get("experience_max") or 0
        if emax and emax < emin:
            self.add_error("experience_max", "Maximum experience cannot be lower than minimum.")
        dl = d.get("deadline")
        if dl and dl < date.today() and d.get("status") == "open":
            self.add_error("deadline", "An open job needs a deadline that is today or later.")
        return d
