from datetime import datetime
from django.contrib.auth.hashers import check_password, make_password
from mongoengine import (BooleanField, DateTimeField, Document, EmailField, StringField)

ROLES = (("candidate", "Candidate"), ("recruiter", "Recruiter"), ("admin", "Administrator"))

class User(Document):
    email = EmailField(required=True, unique=True)
    password_hash = StringField(required=True)
    role = StringField(required=True, choices=[r[0] for r in ROLES])
    full_name = StringField(max_length=120, default="")
    is_verified = BooleanField(default=False)
    is_active = BooleanField(default=True)      # False = suspended by admin
    created_at = DateTimeField(default=datetime.utcnow)
    last_login = DateTimeField()

    meta = {"collection": "users", "indexes": ["role", "-created_at"]}

    is_authenticated = True

    def set_password(self, raw):
        self.password_hash = make_password(raw)

    def check_password(self, raw):
        return check_password(raw, self.password_hash)

    def save(self, *a, **kw):
        if self.email:
            self.email = self.email.strip().lower()
        return super().save(*a, **kw)

    def __str__(self):
        return self.email
