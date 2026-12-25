from datetime import datetime
from mongoengine import (DateTimeField, Document, FloatField, ReferenceField, StringField, CASCADE, NULLIFY)
from accounts.models import User
from candidates.models import CandidateProfile
from jobs.models import Job
from resumes.models import Resume

STATUSES = [("applied", "Applied"), ("under_review", "Under Review"), ("shortlisted", "Shortlisted"),
            ("interview_scheduled", "Interview Scheduled"), ("selected", "Selected"),
            ("rejected", "Rejected"), ("withdrawn", "Withdrawn")]
STATUS_LABEL = dict(STATUSES)
RECRUITER_STATUSES = ["under_review", "shortlisted", "interview_scheduled", "selected", "rejected"]
WITHDRAWABLE = ["applied", "under_review", "shortlisted"]

class Application(Document):
    candidate = ReferenceField(CandidateProfile, required=True, reverse_delete_rule=CASCADE)
    job = ReferenceField(Job, required=True, reverse_delete_rule=CASCADE)
    resume = ReferenceField(Resume, reverse_delete_rule=NULLIFY)
    cover_letter = StringField(max_length=3000, default="")
    status = StringField(choices=[s[0] for s in STATUSES], default="applied")
    internal_notes = StringField(max_length=3000, default="")
    match_score = FloatField(default=0)
    applied_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)

    meta = {"collection": "applications",
            "indexes": ["candidate", "job", "status",
                        {"fields": ["candidate", "job"], "unique": True}]}

    @property
    def status_label(self):
        return STATUS_LABEL.get(self.status, self.status)

class ApplicationHistory(Document):
    application = ReferenceField(Application, required=True, reverse_delete_rule=CASCADE)
    old_status = StringField(default="")
    new_status = StringField(required=True)
    changed_by = ReferenceField(User)
    note = StringField(default="")
    timestamp = DateTimeField(default=datetime.utcnow)
    meta = {"collection": "application_history", "indexes": ["application", "-timestamp"]}
