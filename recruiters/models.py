from datetime import datetime
from mongoengine import DateTimeField, Document, ReferenceField, StringField
from accounts.models import User
from companies.models import Company

APPROVAL = (("pending", "Pending"), ("approved", "Approved"), ("suspended", "Suspended"))

class RecruiterProfile(Document):
    user = ReferenceField(User, required=True, unique=True)
    company = ReferenceField(Company)
    full_name = StringField(max_length=120, default="")
    phone = StringField(max_length=20, default="")
    designation = StringField(max_length=100, default="")
    approval_status = StringField(choices=[a[0] for a in APPROVAL], default="pending")
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {"collection": "recruiter_profiles", "indexes": ["company", "approval_status"]}

    @property
    def is_approved(self):
        return self.approval_status == "approved"
