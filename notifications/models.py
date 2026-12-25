from datetime import datetime
from mongoengine import BooleanField, DateTimeField, Document, ReferenceField, StringField, CASCADE
from accounts.models import User

class Notification(Document):
    user = ReferenceField(User, required=True, reverse_delete_rule=CASCADE)
    message = StringField(required=True, max_length=400)
    kind = StringField(default="info")
    link = StringField(default="")
    is_read = BooleanField(default=False)
    created_at = DateTimeField(default=datetime.utcnow)
    meta = {"collection": "notifications", "indexes": ["user", ("user", "is_read"), "-created_at"]}

def notify(user, message, kind="info", link=""):
    return Notification(user=user, message=message[:400], kind=kind, link=link).save()

def unread_count(user):
    return Notification.objects(user=user, is_read=False).count()
