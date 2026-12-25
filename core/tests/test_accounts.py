from django.core import mail
from django.core import signing
from accounts.models import User
from .base import MongoTestCase, PW

class AuthTests(MongoTestCase):
    def reg(self, role="candidate", **kw):
        data = {"full_name": "Asha Rao", "email": "asha@test.com", "password": PW, "confirm_password": PW}
        if role == "recruiter":
            data["company_name"] = "Acme"
        data.update(kw)
        return self.client.post(f"/accounts/register/{role}/", data)

    def test_candidate_registration_hashes_password_and_sends_verification(self):
        r = self.reg()
        self.assertEqual(r.status_code, 302)
        u = User.objects(email="asha@test.com").first()
        self.assertIsNotNone(u)
        self.assertNotEqual(u.password_hash, PW)
        self.assertTrue(u.password_hash.startswith("pbkdf2_"))
        self.assertFalse(u.is_verified)
        self.assertEqual(len(mail.outbox), 1)

    def test_recruiter_registration_creates_pending_profile_and_company(self):
        from recruiters.models import RecruiterProfile
        self.reg("recruiter", email="r@test.com")
        rp = RecruiterProfile.objects.first()
        self.assertEqual(rp.approval_status, "pending")
        self.assertEqual(rp.company.name, "Acme")

    def test_duplicate_email_and_weak_password_rejected(self):
        self.reg()
        r = self.reg()
        self.assertContains(r, "already exists")
        r = self.reg(email="b@test.com", password="weak", confirm_password="weak")
        self.assertContains(r, "Password must be")
        self.assertEqual(User.objects.count(), 1)

    def test_password_mismatch(self):
        r = self.reg(confirm_password="Different1")
        self.assertContains(r, "do not match")

    def test_unverified_cannot_login_then_verify_works(self):
        self.reg()
        self.login("asha@test.com")
        self.assertEqual(self.client.get("/candidate/dashboard/").status_code, 302)
        token = signing.dumps({"uid": str(User.objects.first().id)}, salt="verify-email")
        self.assertEqual(self.client.get(f"/accounts/verify/{token}/").status_code, 200)
        self.assertTrue(User.objects.first().is_verified)
        r = self.login("asha@test.com")
        self.assertRedirects(r, "/dashboard/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/candidate/dashboard/").status_code, 200)

    def test_bad_verification_token(self):
        self.assertContains(self.client.get("/accounts/verify/garbage/"), "invalid or has expired")

    def test_login_wrong_password_generic_message(self):
        self.make_user("candidate", "c@test.com")
        r = self.login("c@test.com", "WrongPass1")
        self.assertContains(r, "Invalid email or password")
        r = self.login("nobody@test.com")
        self.assertContains(r, "Invalid email or password")

    def test_logout_requires_post_and_clears_session(self):
        self.make_user("candidate", "c@test.com"); self.login("c@test.com")
        self.assertEqual(self.client.get("/accounts/logout/").status_code, 405)
        self.client.post("/accounts/logout/")
        self.assertEqual(self.client.get("/candidate/dashboard/").status_code, 302)

    def test_open_redirect_is_blocked(self):
        self.make_user("candidate", "c@test.com")
        r = self.client.post("/accounts/login/?next=https://evil.example/", {"email": "c@test.com", "password": PW})
        self.assertNotIn("evil", r["Location"])

    def test_admin_must_use_admin_login(self):
        self.make_user("admin", "a@test.com")
        self.assertContains(self.login("a@test.com"), "Invalid email or password")
        r = self.login("a@test.com", url="/accounts/admin-login/")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get("/portal-admin/").status_code, 200)

    def test_suspended_user_cannot_login(self):
        u = self.make_user("candidate", "c@test.com"); u.is_active = False; u.save()
        self.assertContains(self.login("c@test.com"), "suspended")

    def test_password_reset_flow_single_use(self):
        u = self.make_user("candidate", "c@test.com")
        self.client.post("/accounts/forgot/", {"email": "c@test.com"})
        self.client.post("/accounts/forgot/", {"email": "ghost@test.com"})   # same response, no mail
        self.assertEqual(len(mail.outbox), 1)
        link = [l for l in mail.outbox[0].body.splitlines() if "/accounts/reset/" in l][0]
        path = "/" + link.split("/", 3)[3]
        r = self.client.post(path, {"password": "NewStrong1", "confirm_password": "NewStrong1"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects(email="c@test.com").first().check_password("NewStrong1"))
        self.assertContains(self.client.get(path), "invalid, expired or already used")

    def test_rate_limit_on_login(self):
        for _ in range(15):
            self.login("x@test.com", "bad")
        self.assertEqual(self.login("x@test.com", "bad").status_code, 429)

    def test_csrf_enforced(self):
        from django.test import Client
        c = Client(enforce_csrf_checks=True)
        self.assertEqual(c.post("/accounts/login/", {"email": "a@b.com", "password": "x"}).status_code, 403)

class RBACTests(MongoTestCase):
    def test_anonymous_redirected_and_wrong_role_forbidden(self):
        self.make_user("candidate", "c@test.com"); self.make_user("recruiter", "r@test.com")
        for url in ["/candidate/dashboard/", "/recruiter/dashboard/", "/portal-admin/", "/applications/mine/"]:
            self.assertEqual(self.client.get(url).status_code, 302, url)
        self.login("c@test.com")
        for url in ["/recruiter/dashboard/", "/portal-admin/", "/jobs/new/", "/applications/manage/", "/analytics/api/admin/"]:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.client.post("/accounts/logout/"); self.login("r@test.com")
        for url in ["/candidate/dashboard/", "/portal-admin/", "/resumes/", "/recommendations/", "/jobs/saved/"]:
            self.assertEqual(self.client.get(url).status_code, 403, url)

    def test_public_pages(self):
        for url in ["/", "/about/", "/contact/", "/jobs/", "/accounts/login/", "/accounts/register/candidate/", "/accounts/register/recruiter/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
