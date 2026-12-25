from datetime import datetime
from mongoengine import (DateTimeField, Document, ReferenceField, StringField, CASCADE)
from accounts.models import User
from applications.models import Application
from candidates.models import CandidateProfile

INTERVIEW_TYPES = [("online", "Online"), ("in_person", "In-person"),
                   ("technical", "Technical"), ("hr", "HR")]

class Interview(Document):
    application = ReferenceField(Application, required=True, reverse_delete_rule=CASCADE)
    candidate = ReferenceField(CandidateProfile, required=True, reverse_delete_rule=CASCADE)
    recruiter = ReferenceField(User, required=True)
    scheduled_at = DateTimeField(required=True)
    interview_type = StringField(choices=INTERVIEW_TYPES, default="online")
    meeting_link = StringField(max_length=300, default="")
    instructions = StringField(max_length=2000, default="")
    created_at = DateTimeField(default=datetime.utcnow)
    meta = {"collection": "interviews", "indexes": ["candidate", "recruiter", "scheduled_at"]}
