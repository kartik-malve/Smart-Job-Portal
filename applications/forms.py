from django import forms
from core.forms import PortalForm
from .models import RECRUITER_STATUSES, STATUS_LABEL

class ApplyForm(PortalForm):
    resume = forms.ChoiceField(required=False, label="Select resume")
    cover_letter = forms.CharField(widget=forms.Textarea(attrs={"rows": 6}), max_length=3000, min_length=20,
                                   label="Cover letter", error_messages={"min_length": "Please write at least 20 characters."})

    def __init__(self, *a, resumes=(), **kw):
        super().__init__(*a, **kw)
        self.fields["resume"].choices = [("", "-- No resume attached --")] + [(str(r.id), r.original_name) for r in resumes]

class StatusForm(PortalForm):
    status = forms.ChoiceField(choices=[(s, STATUS_LABEL[s]) for s in RECRUITER_STATUSES])
    note = forms.CharField(max_length=500, required=False, label="Note for history")

class NotesForm(PortalForm):
    internal_notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), max_length=3000, required=False, label="Internal notes (not visible to candidate)")
