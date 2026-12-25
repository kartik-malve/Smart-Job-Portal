from datetime import datetime
from mongoengine import DateTimeField, Document, ReferenceField, StringField
from accounts.models import User

COMPANY_SIZES = ["1-10", "11-50", "51-200", "201-500", "501-1000", "1000+"]

class Company(Document):
    name = StringField(required=True, max_length=150)
    logo = StringField(default="")           # relative path under MEDIA_ROOT
    industry = StringField(max_length=100, default="")
    description = StringField(max_length=3000, default="")
    website = StringField(max_length=200, default="")
    location = StringField(max_length=150, default="")
    contact_email = StringField(max_length=150, default="")
    size = StringField(choices=COMPANY_SIZES, default="1-10")
    created_by = ReferenceField(User)
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {"collection": "companies", "indexes": ["name", "created_by"]}

    def __str__(self):
        return self.name
