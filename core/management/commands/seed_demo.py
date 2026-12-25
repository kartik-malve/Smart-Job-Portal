"""Safe demo data seeder. All people/companies are FICTIONAL; emails use the reserved example.com domain.
Only touches records whose email ends with @demo.example.com (use --reset to remove them first)."""
import random
from datetime import datetime, timedelta
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from accounts.models import User
from applications.models import Application, ApplicationHistory
from candidates.models import CandidateProfile
from companies.models import Company
from core.mongo import ensure_all_indexes
from interviews.models import Interview
from jobs.models import Job
from notifications.models import notify
from recommendations.engine import match_one
from recruiters.models import RecruiterProfile

PASSWORD = "DemoPass#123"
DOMAIN = "@demo.example.com"

COMPANIES = [("Nimbus Software Pvt Ltd (DEMO)", "Software", "Pune"), ("GreenLeaf Analytics (DEMO)", "Data & Analytics", "Bengaluru"),
             ("Orbit Cloud Systems (DEMO)", "Cloud", "Hyderabad"), ("Pixel Forge Studio (DEMO)", "Design", "Mumbai"),
             ("Sahyadri FinTech (DEMO)", "Finance", "Nashik")]
JOBS = [
 ("Python Django Developer", "Software", ["python", "django", "mongodb", "rest api"], ["docker", "git"], "MCA / B.Tech", 1, 3, "full_time", 600000, 1000000, "hybrid"),
 ("Junior Data Analyst", "Data", ["python", "sql", "excel", "data analysis"], ["power bi", "pandas"], "Bachelor's degree", 0, 2, "full_time", 350000, 600000, "onsite"),
 ("Machine Learning Engineer", "AI/ML", ["python", "machine learning", "scikit-learn", "pandas", "numpy"], ["tensorflow", "docker"], "MCA / M.Tech", 2, 5, "full_time", 900000, 1600000, "remote"),
 ("Frontend Developer (React)", "Software", ["javascript", "react", "html", "css"], ["typescript", "bootstrap"], "Bachelor's degree", 1, 3, "full_time", 500000, 900000, "hybrid"),
 ("Full Stack Developer", "Software", ["python", "django", "javascript", "mongodb", "html", "css"], ["react", "aws"], "MCA / B.Tech", 2, 4, "full_time", 700000, 1200000, "onsite"),
 ("DevOps Engineer", "Cloud", ["docker", "kubernetes", "aws", "linux", "ci/cd"], ["terraform", "python"], "Bachelor's degree", 3, 6, "full_time", 1000000, 1800000, "remote"),
 ("Software Engineering Intern", "Software", ["python", "git", "html"], ["django", "javascript"], "Pursuing degree", 0, 0, "internship", 120000, 180000, "onsite"),
 ("UI/UX Designer", "Design", ["figma", "ui/ux", "photoshop"], ["html", "css"], "Bachelor's degree", 1, 3, "full_time", 400000, 800000, "hybrid"),
 ("Backend Developer (Node.js)", "Software", ["node.js", "express.js", "mongodb", "rest api", "javascript"], ["docker", "redis"], "Bachelor's degree", 2, 4, "full_time", 650000, 1100000, "remote"),
 ("QA Automation Engineer", "Testing", ["selenium", "python", "pytest", "testing"], ["ci/cd", "jira"], "Bachelor's degree", 1, 4, "full_time", 450000, 850000, "onsite"),
 ("Cloud Support Associate", "Cloud", ["aws", "linux", "networking"], ["python", "bash"], "Bachelor's degree", 0, 2, "full_time", 380000, 620000, "onsite"),
 ("Data Scientist", "AI/ML", ["python", "statistics", "machine learning", "pandas", "sql"], ["natural language processing", "tableau"], "MCA / M.Sc / M.Tech", 3, 6, "full_time", 1200000, 2000000, "hybrid"),
 ("Android Developer", "Mobile", ["kotlin", "android", "rest api"], ["firebase", "git"], "Bachelor's degree", 1, 3, "full_time", 500000, 900000, "hybrid"),
 ("Technical Content Writer", "Content", ["content writing", "seo", "communication"], ["git", "html"], "Any graduate", 0, 2, "part_time", 200000, 360000, "remote"),
 ("Cybersecurity Analyst", "Security", ["cybersecurity", "networking", "linux"], ["python", "bash"], "Bachelor's degree", 2, 5, "contract", 700000, 1300000, "onsite"),
 ("Java Spring Boot Developer", "Software", ["java", "spring boot", "mysql", "rest api"], ["docker", "microservices"], "Bachelor's degree", 2, 5, "full_time", 700000, 1300000, "onsite"),
]
LOCS = ["Pune", "Bengaluru", "Hyderabad", "Mumbai", "Nashik", "Remote - India"]
CANDS = [
 ("Aarav Demo", ["python", "django", "mongodb", "html", "css"], 1.5, "master", "Pune"),
 ("Diya Sample", ["python", "pandas", "sql", "excel", "numpy", "machine learning"], 2, "master", "Bengaluru"),
 ("Kabir Test", ["javascript", "react", "html", "css", "bootstrap"], 1, "bachelor", "Mumbai"),
 ("Meera Example", ["docker", "kubernetes", "aws", "linux", "git"], 3.5, "bachelor", "Hyderabad"),
 ("Rohan Placeholder", ["java", "spring boot", "mysql", "rest api"], 2.5, "bachelor", "Pune"),
 ("Isha Fictional", ["figma", "ui/ux", "photoshop", "html", "css"], 1.5, "bachelor", "Mumbai"),
 ("Vihaan Mock", ["python", "selenium", "pytest", "testing", "git"], 2, "bachelor", "Nashik"),
 ("Anaya Demo", ["python", "html", "git", "javascript"], 0, "master", "Nashik"),
]

class Command(BaseCommand):
    help = "Load fictional demo data (companies, recruiters, candidates, 16 jobs, applications, interviews)."
    def add_arguments(self, p):
        p.add_argument("--reset", action="store_true", help="delete previous demo data first")

    def handle(self, *a, **o):
        ensure_all_indexes()
        if o["reset"]:
            self.reset()
        if User.objects(email__endswith=DOMAIN).first():
            self.stdout.write("Demo data already present (use --reset to rebuild)."); return
        rnd = random.Random(42)
        pw = make_password(PASSWORD)

        def mk(email, role, name, active=True):
            u = User(email=email + DOMAIN, role=role, full_name=name, is_verified=True, is_active=active, password_hash=pw,
                     created_at=datetime.utcnow() - timedelta(days=rnd.randint(1, 150)))
            return u.save()

        mk("admin", "admin", "Demo Administrator")
        recs = []
        for i, (cname, ind, loc) in enumerate(COMPANIES):
            ru = mk(f"recruiter{i+1}", "recruiter", f"Demo Recruiter {i+1}")
            co = Company(name=cname, industry=ind, location=loc, size=["11-50", "51-200", "201-500"][i % 3],
                         description=f"Fictional {ind} company used for demonstration only.", contact_email=ru.email,
                         website="https://example.com", created_by=ru).save()
            RecruiterProfile(user=ru, company=co, full_name=ru.full_name, designation="Talent Acquisition",
                             approval_status="pending" if i == 4 else "approved").save()
            recs.append((ru, co))
        jobs = []
        for i, (title, cat, req, pref, qual, emin, emax, et, smin, smax, mode) in enumerate(JOBS):
            ru, co = recs[i % 4]            # recruiter 5 is pending: owns no jobs
            jobs.append(Job(title=title, company=co, recruiter=ru, category=cat, qualification=qual,
                            description=f"We are hiring a {title} to work on real products. You will design, build and ship features, collaborate with a small team and own quality. Skills: {', '.join(req)}.",
                            responsibilities="Build features; write tests; review code; document your work.",
                            required_skills=req, preferred_skills=pref, experience_min=emin, experience_max=emax,
                            employment_type=et, salary_min=smin, salary_max=smax, location=LOCS[i % len(LOCS)],
                            work_mode=mode, deadline=datetime.utcnow() + timedelta(days=rnd.randint(10, 60)),
                            vacancies=rnd.randint(1, 4), created_at=datetime.utcnow() - timedelta(days=rnd.randint(0, 40))).save())
        profiles = []
        for i, (name, skills, yrs, edu, loc) in enumerate(CANDS):
            cu = mk(f"candidate{i+1}", "candidate", name)
            profiles.append(CandidateProfile(user=cu, full_name=name, phone=f"90000000{i:02d}", location=loc, skills=skills,
                soft_skills=["communication", "teamwork"], experience_years=yrs, highest_education=edu,
                college_name="Demo Institute of Technology", graduation_year="2025",
                objective=f"Aspiring professional with hands-on project experience in {', '.join(skills[:3])}.",
                education=[{"degree": "MCA" if edu == "master" else "B.Tech", "college": "Demo Institute of Technology", "year": "2025"}],
                projects=[{"name": "Demo Project", "description": f"Built an application using {', '.join(skills[:3])}."}],
                certifications=["Fictional Certification Course"]).save())
        statuses = ["applied", "under_review", "shortlisted", "interview_scheduled", "rejected", "selected"]
        n = 0
        for p in profiles:
            ranked = sorted(jobs, key=lambda j: -match_one(p, j)["score"])[:3]
            for j in ranked:
                st = rnd.choice(statuses)
                app = Application(candidate=p, job=j, status=st, match_score=match_one(p, j)["score"],
                                  cover_letter="I am excited to apply for this role and believe my skills are a strong fit. (demo)",
                                  applied_at=datetime.utcnow() - timedelta(days=rnd.randint(1, 20))).save()
                ApplicationHistory(application=app, new_status="applied", changed_by=p.user, note="Application submitted").save()
                if st != "applied":
                    ApplicationHistory(application=app, old_status="applied", new_status=st, changed_by=j.recruiter).save()
                if st == "interview_scheduled":
                    Interview(application=app, candidate=p, recruiter=j.recruiter, scheduled_at=datetime.now() + timedelta(days=rnd.randint(1, 10), hours=2),
                              interview_type=rnd.choice(["online", "technical", "hr"]), meeting_link="https://meet.example.com/demo",
                              instructions="Keep your resume handy.").save()
                notify(j.recruiter, f"New application from {p.full_name} for '{j.title}'.", "application", f"/applications/{app.id}/")
                n += 1
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(COMPANIES)} companies, {len(jobs)} jobs, {len(profiles)} candidates, {n} applications."))
        self.stdout.write(f"All demo accounts use password: {PASSWORD}")
        self.stdout.write(f"  admin{DOMAIN} (log in at /accounts/admin-login/)\n  recruiter1{DOMAIN} .. recruiter4{DOMAIN} (approved), recruiter5{DOMAIN} (pending approval)\n  candidate1{DOMAIN} .. candidate8{DOMAIN}")

    def reset(self):
        users = list(User.objects(email__endswith=DOMAIN))
        for co in Company.objects(created_by__in=users):
            for j in Job.objects(company=co):
                j.delete()
            co.delete()
        for u in users:
            CandidateProfile.objects(user=u).delete(); RecruiterProfile.objects(user=u).delete(); u.delete()
