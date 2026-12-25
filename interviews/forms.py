from datetime import datetime
from django import forms
from core.forms import PortalForm
from .models import INTERVIEW_TYPES

class InterviewForm(PortalForm):
    scheduled_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
                                       input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"], label="Date and time")
    interview_type = forms.ChoiceField(choices=INTERVIEW_TYPES)
    meeting_link = forms.URLField(required=False, help_text="Required for online interviews")
    instructions = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), max_length=2000, required=False)

    def clean_scheduled_at(self):
        v = self.cleaned_data["scheduled_at"]
        if v < datetime.now():
            raise forms.ValidationError("Interview time must be in the future.")
        return v

    def clean(self):
        d = super().clean()
        if d.get("interview_type") == "online" and not d.get("meeting_link"):
            self.add_error("meeting_link", "Add a meeting link for online interviews.")
        return d
