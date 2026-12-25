from datetime import date, datetime
from mongoengine import (BooleanField, DateTimeField, Document, IntField, ListField,
                         ReferenceField, StringField, CASCADE)
from accounts.models import User
from companies.models import Company
from candidates.models import CandidateProfile

EMPLOYMENT_TYPES = [("full_time", "Full-time"), ("part_time", "Part-time"),
                    ("internship", "Internship"), ("contract", "Contract")]
WORK_MODES = [("onsite", "On-site"), ("remote", "Remote"), ("hybrid", "Hybrid")]
JOB_STATUS = [("open", "Open"), ("closed", "Closed"), ("draft", "Draft")]

class Job(Document):
    title = StringField(required=True, max_length=150)
    company = ReferenceField(Company, required=True)
    recruiter = ReferenceField(User, required=True)
    category = StringField(max_length=60, default="Software")
    description = StringField(required=True, max_length=6000)
    responsibilities = StringField(max_length=4000, default="")
    required_skills = ListField(StringField(max_length=60))
    preferred_skills = ListField(StringField(max_length=60))
    qualification = StringField(max_length=150, default="")
    experience_min = IntField(default=0, min_value=0)
    experience_max = IntField(default=0, min_value=0)
    employment_type = StringField(choices=EMPLOYMENT_TYPES, default="full_time")
    salary_min = IntField(default=0, min_value=0)     # annual, INR
    salary_max = IntField(default=0, min_value=0)
    location = StringField(required=True, max_length=120)
    work_mode = StringField(choices=WORK_MODES, default="onsite")
    deadline = DateTimeField(required=True)
    vacancies = IntField(default=1, min_value=1)
    status = StringField(choices=JOB_STATUS, default="open")
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {"collection": "jobs",
            "indexes": ["title", "location", "required_skills", "company", "recruiter",
                        "-created_at", ("status", "deadline")]}

    @property
    def is_open(self):
        return self.status == "open" and self.deadline.date() >= date.today()

    def text_blob(self):
        return " ".join([self.title, self.description, self.responsibilities,
                         " ".join(self.required_skills), " ".join(self.preferred_skills),
                         self.qualification])

class SavedJob(Document):
    candidate = ReferenceField(CandidateProfile, required=True, reverse_delete_rule=CASCADE)
    job = ReferenceField(Job, required=True, reverse_delete_rule=CASCADE)
    created_at = DateTimeField(default=datetime.utcnow)
    meta = {"collection": "saved_jobs", "indexes": [{"fields": ["candidate", "job"], "unique": True}]}
