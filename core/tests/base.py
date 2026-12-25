import shutil, tempfile
from datetime import datetime, timedelta
import mongoengine
from django.core.cache import cache
from django.test import Client, SimpleTestCase, override_settings
from accounts.models import User
from candidates.models import CandidateProfile
from companies.models import Company
from core.mongo import connect_db, ensure_all_indexes
from jobs.models import Job
from recruiters.models import RecruiterProfile

from django.contrib.auth.hashers import PBKDF2PasswordHasher
PBKDF2PasswordHasher.iterations = 1000   # fast hashing for tests only; production uses Django's default

PW = "StrongPass1"

class MongoTestCase(SimpleTestCase):
    databases = set()

    def setUp(self):
        self._media = tempfile.mkdtemp()
        self._ov = override_settings(MEDIA_ROOT=self._media, REQUIRE_EMAIL_VERIFICATION=True)
        self._ov.enable()
        connect_db("mongomock://localhost", "test_db")
        mongoengine.get_connection().drop_database("test_db")
        ensure_all_indexes()
        cache.clear()
        self.client = Client()

    def tearDown(self):
        mongoengine.get_connection().drop_database("test_db")
        self._ov.disable()
        shutil.rmtree(self._media, ignore_errors=True)

    # ---- factories
    def make_user(self, role, email, name="Test User", verified=True):
        u = User(email=email, role=role, full_name=name, is_verified=verified)
        u.set_password(PW); u.save()
        return u

    def make_candidate(self, email="cand@test.com", skills=("python", "django", "mongodb"), years=2, edu="master"):
        u = self.make_user("candidate", email, "Cand One")
        p = CandidateProfile(user=u, full_name="Cand One", skills=list(skills), experience_years=years, highest_education=edu,
                             objective="Backend developer").save()
        return u, p

    def make_recruiter(self, email="rec@test.com", approved=True):
        u = self.make_user("recruiter", email, "Rec One")
        co = Company(name="TestCo", created_by=u).save()
        rp = RecruiterProfile(user=u, company=co, full_name="Rec One", approval_status="approved" if approved else "pending").save()
        return u, rp, co

    def make_job(self, rec_user, company, title="Python Developer", skills=("python", "django", "rest api"), **kw):
        d = dict(title=title, company=company, recruiter=rec_user, description="Build backend services with Python and Django.",
                 required_skills=list(skills), location="Pune", deadline=datetime.utcnow() + timedelta(days=15),
                 experience_min=1, qualification="MCA", salary_min=500000, salary_max=900000)
        d.update(kw)
        return Job(**d).save()

    def login(self, email, password=PW, url="/accounts/login/"):
        return self.client.post(url, {"email": email, "password": password})
