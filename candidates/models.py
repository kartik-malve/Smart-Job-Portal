from datetime import datetime
from mongoengine import (DateTimeField, DictField, Document, FloatField, ListField,
                         ReferenceField, StringField)
from accounts.models import User

class CandidateProfile(Document):
    user = ReferenceField(User, required=True, unique=True)
    full_name = StringField(max_length=120, default="")
    phone = StringField(max_length=20, default="")
    photo = StringField(default="")
    location = StringField(max_length=120, default="")
    objective = StringField(max_length=1500, default="")
    education = ListField(DictField())        # {degree, college, year}
    highest_education = StringField(default="")   # diploma|bachelor|master|phd
    college_name = StringField(max_length=150, default="")
    graduation_year = StringField(max_length=4, default="")
    skills = ListField(StringField(max_length=60))          # technical (lower-case)
    soft_skills = ListField(StringField(max_length=60))
    experience_years = FloatField(default=0.0, min_value=0, max_value=50)
    experience = ListField(DictField())       # {title, company, duration, description}
    internships = ListField(DictField())
    certifications = ListField(StringField(max_length=150))
    projects = ListField(DictField())         # {name, description}
    linkedin = StringField(max_length=200, default="")
    github = StringField(max_length=200, default="")
    portfolio = StringField(max_length=200, default="")
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)

    meta = {"collection": "candidate_profiles", "indexes": ["skills", "location"]}

    def save(self, *a, **kw):
        self.updated_at = datetime.utcnow()
        return super().save(*a, **kw)

    def completion(self):
        """Profile completion percentage computed from filled sections."""
        checks = [self.full_name, self.phone, self.photo, self.location, self.objective,
                  self.education or self.college_name, self.skills, self.soft_skills,
                  self.experience or self.internships,
                  self.certifications, self.projects,
                  self.linkedin or self.github or self.portfolio]
        done = sum(1 for c in checks if c)
        return round(done * 100 / len(checks))

    def text_blob(self):
        parts = [self.objective, " ".join(self.skills), " ".join(self.soft_skills),
                 " ".join(self.certifications)]
        for e in self.experience + self.internships:
            parts += [e.get("title", ""), e.get("description", "")]
        for p in self.projects:
            parts += [p.get("name", ""), p.get("description", "")]
        return " ".join(x for x in parts if x)
