"""MongoDB connection (MongoEngine). Supports local MongoDB, Atlas (mongodb+srv://)
and an in-memory mock (mongomock://) used for automated tests / offline demos."""
import mongoengine
from django.conf import settings

def connect_db(uri=None, db=None):
    uri = uri or settings.MONGODB_URI
    db = db or settings.MONGODB_DB
    mongoengine.disconnect_all()
    if uri.startswith("mongomock://"):
        import mongomock
        return mongoengine.connect(db=db, mongo_client_class=mongomock.MongoClient)
    return mongoengine.connect(db=db, host=uri, serverSelectionTimeoutMS=5000)

def check_connection():
    """Return (ok, message). Used by the `checkdb` command."""
    try:
        mongoengine.get_connection().admin.command("ping")
        return True, "MongoDB connection OK"
    except Exception as exc:  # noqa
        return False, f"MongoDB connection FAILED: {exc}"

def ensure_all_indexes():
    from accounts.models import User
    from candidates.models import CandidateProfile
    from recruiters.models import RecruiterProfile
    from companies.models import Company
    from jobs.models import Job, SavedJob
    from resumes.models import Resume
    from applications.models import Application, ApplicationHistory
    from interviews.models import Interview
    from notifications.models import Notification
    for m in (User, CandidateProfile, RecruiterProfile, Company, Job, SavedJob, Resume,
              Application, ApplicationHistory, Interview, Notification):
        m.ensure_indexes()
