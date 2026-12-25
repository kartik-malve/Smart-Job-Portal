import os
from datetime import datetime, timedelta
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from applications.models import Application, ApplicationHistory
from candidates.models import CandidateProfile
from interviews.models import Interview
from jobs.models import Job, SavedJob
from notifications.models import Notification
from recommendations.engine import match_one, rank_jobs
from resumes.models import Resume
from resumes.parser import parse_resume
from .base import MongoTestCase, PW

JOB_POST = {"title": "Backend Dev", "category": "Software", "description": "Build APIs", "required_skills": "Python, Django",
            "preferred_skills": "docker", "experience_min": 1, "employment_type": "full_time", "location": "Pune",
            "work_mode": "remote", "deadline": (datetime.now() + timedelta(days=20)).strftime("%Y-%m-%d"), "vacancies": 2, "status": "open"}

class ProfileTests(MongoTestCase):
    def test_candidate_profile_update_and_completion(self):
        u, p = self.make_candidate(); self.login(u.email)
        before = p.completion()
        r = self.client.post("/candidate/profile/", {"full_name": "Cand One", "phone": "9876543210", "location": "Pune", "skills": "Python, Django, MongoDB",
            "education": "MCA | ABC College | 2026", "projects": "Portal | Job portal", "linkedin": "https://linkedin.com/in/x", "experience_years": "2"})
        self.assertEqual(r.status_code, 302)
        p.reload()
        self.assertEqual(p.skills, ["python", "django", "mongodb"])
        self.assertEqual(p.education[0]["college"], "ABC College")
        self.assertGreater(p.completion(), before)

    def test_profile_validation(self):
        u, p = self.make_candidate(); self.login(u.email)
        r = self.client.post("/candidate/profile/", {"full_name": "X", "phone": "abc", "linkedin": "notaurl", "graduation_year": "12"})
        self.assertContains(r, "valid phone"); self.assertContains(r, "Enter a valid URL")

    def test_recruiter_profile_and_company(self):
        u, rp, co = self.make_recruiter(); self.login(u.email)
        self.client.post("/recruiter/profile/", {"full_name": "New Name", "designation": "HR"})
        rp.reload(); self.assertEqual(rp.designation, "HR")
        r = self.client.post("/companies/edit/", {"name": "TestCo Ltd", "industry": "IT", "size": "11-50"})
        self.assertEqual(r.status_code, 302); co.reload(); self.assertEqual(co.name, "TestCo Ltd")

class JobTests(MongoTestCase):
    def test_job_creation_validation_and_pending_block(self):
        u, rp, co = self.make_recruiter(approved=False); self.login(u.email)
        self.assertEqual(self.client.get("/jobs/new/").status_code, 302)       # pending recruiter blocked
        rp.approval_status = "approved"; rp.save()
        self.assertEqual(self.client.get("/jobs/new/").status_code, 200)
        bad = dict(JOB_POST, deadline="2020-01-01", salary_min=900, salary_max=100)
        r = self.client.post("/jobs/new/", bad)
        self.assertContains(r, "deadline"); self.assertContains(r, "Maximum salary")
        self.assertEqual(Job.objects.count(), 0)
        r = self.client.post("/jobs/new/", JOB_POST)
        self.assertEqual(r.status_code, 302)
        j = Job.objects.first(); self.assertEqual(j.required_skills, ["python", "django"])

    def test_recruiter_cannot_edit_other_recruiters_job(self):
        u1, _, c1 = self.make_recruiter("r1@test.com"); u2, _, c2 = self.make_recruiter("r2@test.com")
        j = self.make_job(u1, c1); self.login(u2.email)
        self.assertEqual(self.client.get(f"/jobs/{j.id}/edit/").status_code, 404)
        self.assertEqual(self.client.post(f"/jobs/{j.id}/delete/").status_code, 404)
        self.assertEqual(Job.objects.count(), 1)

    def test_job_edit_and_delete(self):
        u, _, co = self.make_recruiter(); j = self.make_job(u, co); self.login(u.email)
        self.client.post(f"/jobs/{j.id}/edit/", dict(JOB_POST, title="Renamed"))
        j.reload(); self.assertEqual(j.title, "Renamed")
        self.client.post(f"/jobs/{j.id}/delete/"); self.assertEqual(Job.objects.count(), 0)

    def test_search_filters_pagination_and_expiry(self):
        u, _, co = self.make_recruiter()
        for i in range(10):
            self.make_job(u, co, title=f"Python Role {i}", location="Pune")
        self.make_job(u, co, title="Java Dev", skills=("java",), location="Mumbai", employment_type="internship", work_mode="remote", salary_max=2000000)
        self.make_job(u, co, title="Expired Role", deadline=datetime.utcnow() - timedelta(days=1))
        self.make_job(u, co, title="Closed Role", status="closed")
        r = self.client.get("/jobs/"); self.assertEqual(r.context["page"].paginator.count, 11)
        self.assertEqual(len(r.context["page"]), 8)                                 # pagination
        self.assertNotContains(r, "Expired Role"); self.assertNotContains(r, "Closed Role")
        self.assertEqual(self.client.get("/jobs/?q=java").context["page"].paginator.count, 1)
        self.assertEqual(self.client.get("/jobs/?skill=JAVA").context["page"].paginator.count, 1)
        self.assertEqual(self.client.get("/jobs/?location=mumbai").context["page"].paginator.count, 1)
        self.assertEqual(self.client.get("/jobs/?company=testco").context["page"].paginator.count, 11)
        self.assertEqual(self.client.get("/jobs/?type=internship").context["page"].paginator.count, 1)
        self.assertEqual(self.client.get("/jobs/?mode=remote").context["page"].paginator.count, 1)
        self.assertEqual(self.client.get("/jobs/?salary=1500000").context["page"].paginator.count, 1)

    def test_bookmark_toggle(self):
        u, _, co = self.make_recruiter(); j = self.make_job(u, co)
        cu, cp = self.make_candidate(); self.login(cu.email)
        h = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
        self.assertEqual(self.client.post(f"/jobs/{j.id}/save/", **h).json(), {"saved": True})
        self.assertEqual(SavedJob.objects.count(), 1)
        self.assertEqual(self.client.get("/jobs/saved/").status_code, 200)
        self.assertEqual(self.client.post(f"/jobs/{j.id}/save/", **h).json(), {"saved": False})

    def test_invalid_object_id_is_404(self):
        self.assertEqual(self.client.get("/jobs/not-an-id/").status_code, 404)

class RecommendationTests(MongoTestCase):
    def test_spec_example_scores_from_real_logic(self):
        u, _, co = self.make_recruiter()
        j = self.make_job(u, co, skills=("python", "django", "rest api", "mongodb", "javascript"), preferred_skills=[], experience_min=0, qualification="")
        cu, p = self.make_candidate(skills=("python", "django", "mongodb", "html", "css"))
        m = match_one(p, j)
        self.assertEqual(m["matching"], ["django", "mongodb", "python"])
        self.assertEqual(m["missing"], ["javascript", "rest api"])
        self.assertTrue(0 < m["score"] < 100)
        self.assertEqual(m, match_one(p, j))            # deterministic, not random
        self.assertTrue(m["explanation"]); self.assertTrue(m["learning"])

    def test_better_candidate_scores_higher_and_ranking_sorted(self):
        u, _, co = self.make_recruiter()
        j1 = self.make_job(u, co, title="Python Dev", skills=("python", "django")); j2 = self.make_job(u, co, title="Java Dev", skills=("java", "spring boot"))
        _, p = self.make_candidate(skills=("python", "django"))
        ranked = rank_jobs(p, [j2, j1])
        self.assertEqual(ranked[0][0].title, "Python Dev"); self.assertGreater(ranked[0][1]["score"], ranked[1][1]["score"])
        _, weak = self.make_candidate("w@test.com", skills=("cooking",), years=0)
        self.assertLess(match_one(weak, j1)["score"], match_one(p, j1)["score"])

    def test_alias_matching(self):
        u, _, co = self.make_recruiter(); j = self.make_job(u, co, skills=("javascript", "mongodb"))
        _, p = self.make_candidate(skills=("js", "mongo"))
        self.assertEqual(match_one(p, j)["missing"], [])

    def test_recommended_page(self):
        u, _, co = self.make_recruiter(); self.make_job(u, co)
        cu, p = self.make_candidate(); self.login(cu.email)
        r = self.client.get("/recommendations/"); self.assertEqual(r.status_code, 200); self.assertContains(r, "Python Developer")

class ResumeTests(MongoTestCase):
    TEXT = ["Priya Sharma", "priya.sharma@example.com", "+91 98765 43210", "", "EDUCATION", "MCA, Demo Institute, 2026",
            "SKILLS", "Python, Django, MongoDB, REST API, Git", "EXPERIENCE", "Intern at Demo Corp built Django APIs",
            "PROJECTS", "Job Portal using Django and MongoDB", "CERTIFICATIONS", "Python Fundamentals Certificate"]

    def pdf_bytes(self, lines=None):
        import pymupdf as fitz
        d = fitz.open(); pg = d.new_page(); y = 72
        for l in (lines or self.TEXT):
            pg.insert_text((72, y), l or " "); y += 18
        out = d.tobytes(); d.close(); return out

    def docx_bytes(self):
        import docx, io
        d = docx.Document()
        for l in self.TEXT: d.add_paragraph(l)
        b = io.BytesIO(); d.save(b); return b.getvalue()

    def upload(self, name, content):
        return self.client.post("/resumes/", {"file": SimpleUploadedFile(name, content)})

    def test_pdf_upload_parse_and_verify(self):
        cu, p = self.make_candidate(); self.login(cu.email)
        r = self.upload("cv.pdf", self.pdf_bytes()); self.assertEqual(r.status_code, 302)
        res = Resume.objects.first(); d = res.parsed_data
        self.assertEqual(d["email"], "priya.sharma@example.com"); self.assertEqual(d["name"], "Priya Sharma")
        self.assertIn("python", d["skills"]); self.assertIn("mongodb", d["skills"]); self.assertTrue(d["phone"].startswith("+91"))
        self.assertTrue(d["education"]); self.assertTrue(d["certifications"])
        self.assertFalse(res.verified)
        self.assertEqual(self.client.get(r["Location"]).status_code, 200)       # review page
        r = self.client.post(f"/resumes/{res.id}/review/", {"name": "Priya Sharma", "email": "priya.sharma@example.com", "skills": "python, django, flask", "add_to_profile": "on"})
        res.reload(); p.reload()
        self.assertTrue(res.verified); self.assertIn("flask", p.skills)          # manual correction accepted

    def test_docx_upload(self):
        cu, p = self.make_candidate(); self.login(cu.email)
        self.upload("cv.docx", self.docx_bytes())
        self.assertIn("django", Resume.objects.first().parsed_data["skills"])

    def test_upload_validation(self):
        cu, p = self.make_candidate(); self.login(cu.email)
        self.assertContains(self.upload("evil.exe", b"MZ..."), "Only PDF and DOCX")
        self.assertContains(self.upload("fake.pdf", b"not really a pdf"), "does not match")
        self.assertContains(self.upload("big.pdf", b"%PDF" + b"0" * (6 * 1024 * 1024)), "smaller than")
        self.assertEqual(Resume.objects.count(), 0)

    def test_corrupt_pdf_falls_back_to_manual(self):
        cu, p = self.make_candidate(); self.login(cu.email)
        r = self.upload("cv.pdf", b"%PDF-1.4 garbage"); self.assertEqual(r.status_code, 302)
        self.assertEqual(Resume.objects.count(), 1)

    def test_parser_does_not_invent_data(self):
        d = parse_resume("Some Person\nI like gardening and cooking.")
        self.assertEqual(d["skills"], []); self.assertEqual(d["email"], ""); self.assertEqual(d["phone"], "")

    def test_analysis_for_job(self):
        u, _, co = self.make_recruiter(); j = self.make_job(u, co, skills=("python", "django", "docker"))
        cu, p = self.make_candidate(); self.login(cu.email); self.upload("cv.pdf", self.pdf_bytes())
        res = Resume.objects.first()
        r = self.client.get(f"/resumes/analysis/?resume={res.id}&job={j.id}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["result"]["match"]["missing"], ["docker"]); self.assertGreater(r.context["result"]["completeness"], 50)

    def test_resume_download_authorisation(self):
        ru, _, co = self.make_recruiter(); j = self.make_job(ru, co)
        ou, _, oco = self.make_recruiter("other@test.com")
        cu, p = self.make_candidate(); other_u, other_p = self.make_candidate("c2@test.com")
        self.login(cu.email); self.upload("cv.pdf", self.pdf_bytes()); res = Resume.objects.first()
        self.assertEqual(self.client.get(f"/resumes/{res.id}/download/").status_code, 200)
        self.client.post("/accounts/logout/"); self.login(other_u.email)
        self.assertEqual(self.client.get(f"/resumes/{res.id}/download/").status_code, 403)   # other candidate
        self.client.post("/accounts/logout/"); self.login(ru.email)
        self.assertEqual(self.client.get(f"/resumes/{res.id}/download/").status_code, 403)   # no application yet
        Application(candidate=p, job=j, resume=res).save()
        self.assertEqual(self.client.get(f"/resumes/{res.id}/download/").status_code, 200)   # now authorised
        self.client.post("/accounts/logout/"); self.login(ou.email)
        self.assertEqual(self.client.get(f"/resumes/{res.id}/download/").status_code, 403)   # unrelated recruiter

    def test_resumes_not_served_via_public_media(self):
        cu, p = self.make_candidate(); self.login(cu.email); self.upload("cv.pdf", self.pdf_bytes())
        res = Resume.objects.first()
        self.assertEqual(self.client.get(f"/media/{res.file_path}").status_code, 404)
        self.assertEqual(self.client.get("/media/profiles/../resumes/x.pdf").status_code, 404)

class ApplicationTests(MongoTestCase):
    def setUp(self):
        super().setUp()
        self.ru, self.rp, self.co = self.make_recruiter(); self.job = self.make_job(self.ru, self.co)
        self.cu, self.cp = self.make_candidate()
        self.cover = "I am very interested in this role and have relevant experience."

    def apply(self, job=None):
        return self.client.post(f"/applications/apply/{(job or self.job).id}/", {"cover_letter": self.cover, "resume": ""})

    def test_apply_history_and_notifications(self):
        self.login(self.cu.email); r = self.apply(); self.assertEqual(r.status_code, 302)
        app = Application.objects.first(); self.assertEqual(app.status, "applied"); self.assertGreater(app.match_score, 0)
        self.assertEqual(ApplicationHistory.objects(application=app).count(), 1)
        self.assertEqual(Notification.objects(user=self.cu).count(), 1); self.assertEqual(Notification.objects(user=self.ru).count(), 1)

    def test_duplicate_application_prevented(self):
        self.login(self.cu.email); self.apply(); self.apply()
        self.assertEqual(Application.objects.count(), 1)
        from mongoengine.errors import NotUniqueError
        with self.assertRaises(NotUniqueError):               # DB-level unique index
            Application(candidate=self.cp, job=self.job).save()

    def test_cannot_apply_to_expired_or_closed_job(self):
        old = self.make_job(self.ru, self.co, title="Old", deadline=datetime.utcnow() - timedelta(days=2))
        closed = self.make_job(self.ru, self.co, title="Closed", status="closed")
        self.login(self.cu.email); self.apply(old); self.apply(closed)
        self.assertEqual(Application.objects.count(), 0)

    def test_short_cover_letter_rejected(self):
        self.login(self.cu.email)
        self.client.post(f"/applications/apply/{self.job.id}/", {"cover_letter": "hi"})
        self.assertEqual(Application.objects.count(), 0)

    def test_recruiter_status_flow_and_candidate_notified(self):
        self.login(self.cu.email); self.apply(); app = Application.objects.first()
        self.client.post("/accounts/logout/"); self.login(self.ru.email)
        self.assertEqual(self.client.get("/applications/manage/").status_code, 200)
        self.assertEqual(self.client.get(f"/applications/{app.id}/").status_code, 200)
        self.client.post(f"/applications/{app.id}/status/", {"status": "shortlisted", "note": "Good fit"})
        app.reload(); self.assertEqual(app.status, "shortlisted")
        self.assertEqual(ApplicationHistory.objects(application=app).count(), 2)
        self.assertTrue(Notification.objects(user=self.cu, kind="status").first())
        self.client.post(f"/applications/{app.id}/status/", {"status": "hacked"}); app.reload(); self.assertEqual(app.status, "shortlisted")
        self.client.post(f"/applications/{app.id}/notes/", {"internal_notes": "Strong Django"}); app.reload()
        self.assertEqual(app.internal_notes, "Strong Django")

    def test_other_recruiter_and_candidate_cannot_manage(self):
        self.login(self.cu.email); self.apply(); app = Application.objects.first()
        self.assertEqual(self.client.get(f"/applications/{app.id}/").status_code, 403)
        self.client.post("/accounts/logout/"); ou, _, _ = self.make_recruiter("o@test.com"); self.login(ou.email)
        self.assertEqual(self.client.get(f"/applications/{app.id}/").status_code, 403)
        self.assertEqual(self.client.post(f"/applications/{app.id}/status/", {"status": "selected"}).status_code, 403)

    def test_withdraw(self):
        self.login(self.cu.email); self.apply(); app = Application.objects.first()
        self.client.post(f"/applications/{app.id}/withdraw/"); app.reload(); self.assertEqual(app.status, "withdrawn")
        self.assertEqual(self.client.get("/applications/mine/").status_code, 200)
        app.status = "selected"; app.save(); self.client.post(f"/applications/{app.id}/withdraw/"); app.reload()
        self.assertEqual(app.status, "selected")

    def test_candidate_cannot_withdraw_someone_elses(self):
        self.login(self.cu.email); self.apply(); app = Application.objects.first()
        self.client.post("/accounts/logout/"); ou, _ = self.make_candidate("o@test.com"); self.login(ou.email)
        self.assertEqual(self.client.post(f"/applications/{app.id}/withdraw/").status_code, 404)

class InterviewTests(MongoTestCase):
    def setUp(self):
        super().setUp()
        self.ru, _, co = self.make_recruiter(); self.job = self.make_job(self.ru, co)
        self.cu, self.cp = self.make_candidate(); self.app = Application(candidate=self.cp, job=self.job, status="shortlisted").save()
        self.when = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")

    def test_schedule_sends_email_notification_and_updates_status(self):
        self.login(self.ru.email)
        r = self.client.post(f"/interviews/schedule/{self.app.id}/", {"scheduled_at": self.when, "interview_type": "online", "meeting_link": "https://meet.example.com/x", "instructions": "Bring ID"})
        self.assertEqual(r.status_code, 302); self.assertEqual(Interview.objects.count(), 1)
        self.app.reload(); self.assertEqual(self.app.status, "interview_scheduled")
        self.assertEqual(len(mail.outbox), 1); self.assertEqual(mail.outbox[0].to, [self.cu.email])
        self.assertTrue(Notification.objects(user=self.cu, kind="interview").first())
        iv = Interview.objects.first()
        self.client.post(f"/interviews/{iv.id}/edit/", {"scheduled_at": self.when, "interview_type": "hr", "instructions": "Updated"})
        self.assertEqual(len(mail.outbox), 2); self.assertIn("updated", mail.outbox[1].subject)
        self.client.post("/accounts/logout/"); self.login(self.cu.email)
        self.assertContains(self.client.get("/interviews/mine/"), "HR")

    def test_validation(self):
        self.login(self.ru.email)
        past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        self.assertContains(self.client.post(f"/interviews/schedule/{self.app.id}/", {"scheduled_at": past, "interview_type": "hr"}), "future")
        self.assertContains(self.client.post(f"/interviews/schedule/{self.app.id}/", {"scheduled_at": self.when, "interview_type": "online"}), "meeting link")
        self.assertEqual(Interview.objects.count(), 0)

    def test_other_recruiter_forbidden(self):
        ou, _, _ = self.make_recruiter("o@test.com"); self.login(ou.email)
        self.assertEqual(self.client.get(f"/interviews/schedule/{self.app.id}/").status_code, 403)

class NotificationTests(MongoTestCase):
    def test_unread_count_mark_read(self):
        from notifications.models import notify
        u, _ = self.make_candidate(); self.login(u.email)
        n1 = notify(u, "one", link="/jobs/"); notify(u, "two")
        self.assertEqual(self.client.get("/notifications/count/").json(), {"unread": 2})
        self.assertContains(self.client.get("/notifications/"), "one")
        self.client.post(f"/notifications/{n1.id}/read/")
        self.assertEqual(self.client.get("/notifications/count/").json(), {"unread": 1})
        self.client.post("/notifications/read-all/")
        self.assertEqual(self.client.get("/notifications/count/").json(), {"unread": 0})

    def test_cannot_read_others_notification(self):
        from notifications.models import notify
        a, _ = self.make_candidate(); b, _ = self.make_candidate("b@test.com"); n = notify(a, "secret")
        self.login(b.email); self.assertEqual(self.client.post(f"/notifications/{n.id}/read/").status_code, 404)

    def test_new_matching_job_notifies_candidate(self):
        cu, p = self.make_candidate(skills=("python", "django", "rest api")); ru, _, co = self.make_recruiter(); self.login(ru.email)
        self.client.post("/jobs/new/", dict(JOB_POST, required_skills="python, django, rest api", experience_min=0))
        self.assertTrue(Notification.objects(user=cu, kind="recommendation").first())

class AdminAndAnalyticsTests(MongoTestCase):
    def setUp(self):
        super().setUp()
        self.admin = self.make_user("admin", "admin@test.com"); self.ru, self.rp, self.co = self.make_recruiter(approved=False)
        self.job = self.make_job(self.ru, self.co); self.cu, self.cp = self.make_candidate()
        Application(candidate=self.cp, job=self.job, status="shortlisted").save()

    def test_dashboard_uses_real_data_and_all_pages_load(self):
        self.login("admin@test.com", url="/accounts/admin-login/")
        r = self.client.get("/portal-admin/")
        self.assertEqual(r.context["s"]["candidates"], 1); self.assertEqual(r.context["s"]["jobs"], 1)
        self.assertEqual(r.context["s"]["applications"], 1); self.assertEqual(r.context["s"]["pending_recruiters"], 1)
        for u in ["users/", "companies/", "jobs/", "applications/", "reports/", "export/jobs.csv", "export/users.csv"]:
            self.assertEqual(self.client.get("/portal-admin/" + u).status_code, 200, u)
        d = self.client.get("/analytics/api/admin/").json()
        self.assertEqual(d["popular_skills"][0]["count"], 1); self.assertEqual(d["employment_types"], {"full_time": 1})
        self.assertEqual(d["applications_by_category"][0]["count"], 1); self.assertEqual(sum(d["registration_trend"]["values"]), 3)

    def test_approve_and_suspend(self):
        self.login("admin@test.com", url="/accounts/admin-login/")
        self.client.post(f"/portal-admin/recruiters/{self.rp.id}/approve/"); self.rp.reload(); self.assertEqual(self.rp.approval_status, "approved")
        self.assertTrue(Notification.objects(user=self.ru).first())
        self.client.post(f"/portal-admin/users/{self.cu.id}/toggle/"); self.cu.reload(); self.assertFalse(self.cu.is_active)
        self.client.post("/accounts/logout/"); self.assertContains(self.login(self.cu.email), "suspended")

    def test_admin_cannot_suspend_self_and_job_moderation(self):
        self.login("admin@test.com", url="/accounts/admin-login/")
        self.client.post(f"/portal-admin/users/{self.admin.id}/toggle/"); self.admin.reload(); self.assertTrue(self.admin.is_active)
        self.client.post(f"/portal-admin/jobs/{self.job.id}/close/"); self.job.reload(); self.assertEqual(self.job.status, "closed")
        self.client.post(f"/portal-admin/jobs/{self.job.id}/delete/"); self.assertEqual(Job.objects.count(), 0); self.assertEqual(Application.objects.count(), 0)

    def test_recruiter_analytics(self):
        self.rp.approval_status = "approved"; self.rp.save(); self.login(self.ru.email)
        d = self.client.get("/analytics/api/recruiter/").json()
        self.assertEqual(d["total_jobs"], 1); self.assertEqual(d["total_applications"], 1); self.assertEqual(d["shortlisted"], 1)
        self.assertEqual(d["per_job"], [{"title": "Python Developer", "count": 1}])
        self.assertEqual(self.client.get("/analytics/recruiter/").status_code, 200)

class SeedTests(MongoTestCase):
    def test_seed_command(self):
        from django.core.management import call_command
        import io
        call_command("seed_demo", stdout=io.StringIO())
        self.assertGreaterEqual(Job.objects.count(), 15)
        self.assertEqual(Job.objects.distinct("company").__len__(), 4)
        self.assertGreaterEqual(Application.objects.count(), 20); self.assertGreaterEqual(Interview.objects.count(), 0)
        call_command("seed_demo", stdout=io.StringIO())     # idempotent
        self.assertEqual(Job.objects.count(), 16)
        self.login("candidate1@demo.example.com", "DemoPass#123")
        self.assertEqual(self.client.get("/candidate/dashboard/").status_code, 200)


class SmokeTests(MongoTestCase):
    """Log in as each seeded role and open every GET page: none may error."""
    def test_every_page_renders_for_each_role(self):
        from django.core.management import call_command
        import io
        call_command("seed_demo", stdout=io.StringIO())
        from accounts.models import User
        job = Job.objects.first()
        c1 = CandidateProfile.objects(user=User.objects(email="candidate1@demo.example.com").first()).first()
        applied = set(Application.objects(candidate=c1).scalar("job"))
        fresh_job = next(j for j in Job.objects if j not in applied and j.is_open)
        pages = {
            "candidate1@demo.example.com": ["/", "/jobs/", f"/jobs/{job.id}/", "/candidate/dashboard/", "/candidate/profile/", "/recommendations/",
                f"/recommendations/job/{job.id}/", "/jobs/saved/", "/applications/mine/", "/interviews/mine/", "/resumes/", "/resumes/analysis/",
                f"/applications/apply/{fresh_job.id}/", "/notifications/"],
            "recruiter1@demo.example.com": ["/recruiter/dashboard/", "/recruiter/profile/", "/companies/edit/", "/jobs/manage/", "/jobs/new/",
                "/applications/manage/", "/recruiter/candidates/", "/interviews/manage/", "/analytics/recruiter/", "/notifications/"],
            "admin@demo.example.com": ["/portal-admin/", "/portal-admin/users/", "/portal-admin/companies/", "/portal-admin/jobs/",
                "/portal-admin/applications/", "/portal-admin/reports/", "/notifications/"],
        }
        for email, urls in pages.items():
            self.client.post("/accounts/logout/")
            self.login(email, "DemoPass#123", "/accounts/admin-login/" if email.startswith("admin") else "/accounts/login/")
            for u in urls:
                self.assertEqual(self.client.get(u).status_code, 200, f"{email} {u}")
        rec_job = Job.objects(recruiter__in=[__import__("accounts.models", fromlist=["User"]).User.objects(email="recruiter1@demo.example.com").first()]).first()
        self.client.post("/accounts/logout/"); self.login("recruiter1@demo.example.com", "DemoPass#123")
        my_app = Application.objects(job__in=list(Job.objects(recruiter=rec_job.recruiter))).first()
        self.assertEqual(self.client.get(f"/applications/{my_app.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"/interviews/schedule/{my_app.id}/").status_code, 200)
