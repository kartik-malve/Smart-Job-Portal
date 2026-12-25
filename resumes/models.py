from datetime import datetime
from mongoengine import (BooleanField, DateTimeField, DictField, Document, IntField,
                         ReferenceField, StringField, CASCADE)
from candidates.models import CandidateProfile

class Resume(Document):
    candidate = ReferenceField(CandidateProfile, required=True, reverse_delete_rule=CASCADE)
    file_path = StringField(required=True)       # relative to MEDIA_ROOT/resumes
    original_name = StringField(max_length=200)
    file_type = StringField(choices=["pdf", "docx"])
    size = IntField()
    raw_text = StringField(default="")
    parsed_data = DictField()
    verified = BooleanField(default=False)
    uploaded_at = DateTimeField(default=datetime.utcnow)
    meta = {"collection": "resumes", "indexes": ["candidate"]}
