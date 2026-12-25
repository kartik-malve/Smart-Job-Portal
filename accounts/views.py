from datetime import datetime
from django.conf import settings
from django.contrib import messages
from django.core import signing
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from candidates.models import CandidateProfile
from companies.models import Company
from core.emailing import send_email
from core.ratelimit import ratelimit
from recruiters.models import RecruiterProfile
from .forms import ForgotForm, LoginForm, RegisterForm, ResetForm
from .models import User

def _link(name, token):
    return settings.SITE_URL + reverse(name, args=[token])

def send_verification(user):
    token = signing.dumps({"uid": str(user.id)}, salt="verify-email")
    send_email(user.email, "Verify your Smart Job Portal account",
               f"Hello {user.full_name},\n\nPlease verify your email:\n{_link('accounts:verify', token)}\n\nThis link is valid for 3 days.")

@ratelimit("register", limit=10, window=600)
def register(request, role="candidate"):
    if role not in ("candidate", "recruiter"):
        role = "candidate"
    form = RegisterForm(request.POST or None, role=role)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user = User(email=d["email"], role=role, full_name=d["full_name"],
                    is_verified=not settings.REQUIRE_EMAIL_VERIFICATION)
        user.set_password(d["password"])
        user.save()
        if role == "candidate":
            CandidateProfile(user=user, full_name=d["full_name"], phone=d.get("phone", "")).save()
        else:
            company = Company(name=d["company_name"], created_by=user, contact_email=user.email).save()
            RecruiterProfile(user=user, company=company, full_name=d["full_name"], phone=d.get("phone", "")).save()
        if settings.REQUIRE_EMAIL_VERIFICATION:
            send_verification(user)
            messages.success(request, "Account created! Check your email for the verification link.")
        else:
            messages.success(request, "Account created! You can now log in.")
        return redirect("accounts:login")
    return render(request, "accounts/register.html", {"form": form, "role": role})

@ratelimit("login", limit=15, window=300)
def login_view(request, admin_only=False):
    if request.portal_user:
        return redirect("core:dashboard")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects(email=form.cleaned_data["email"].strip().lower()).first()
        ok = user and user.check_password(form.cleaned_data["password"]) and ((user.role == "admin") == admin_only)
        if not ok:
            messages.error(request, "Invalid email or password.")
        elif not user.is_active:
            messages.error(request, "Your account has been suspended. Please contact support.")
        elif not user.is_verified:
            messages.warning(request, "Please verify your email first. We re-sent the link.")
            send_verification(user)
        else:
            request.session.cycle_key()
            request.session["uid"] = str(user.id)
            user.last_login = datetime.utcnow(); user.save()
            nxt = request.GET.get("next", "")
            if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
                return redirect(nxt)
            return redirect("core:dashboard")
    return render(request, "accounts/login.html", {"form": form, "admin_only": admin_only})

def admin_login(request):
    return login_view(request, admin_only=True)

@require_POST
def logout_view(request):
    request.session.flush()
    messages.info(request, "You have been logged out.")
    return redirect("core:landing")

def verify_email(request, token):
    try:
        data = signing.loads(token, salt="verify-email", max_age=3 * 86400)
        user = User.objects(id=data["uid"]).first()
    except signing.BadSignature:
        user = None
    if not user:
        return render(request, "accounts/message.html", {"title": "Verification failed", "ok": False,
                      "text": "This verification link is invalid or has expired."})
    user.is_verified = True; user.save()
    return render(request, "accounts/message.html", {"title": "Email verified", "ok": True,
                  "text": "Your email is verified. You can log in now."})

@ratelimit("forgot", limit=5, window=600)
def forgot_password(request):
    form = ForgotForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects(email=form.cleaned_data["email"].strip().lower()).first()
        if user:
            token = signing.dumps({"uid": str(user.id), "h": user.password_hash[-16:]}, salt="reset-password")
            send_email(user.email, "Reset your password",
                       f"Use this link to reset your password (valid 1 hour, single use):\n{_link('accounts:reset', token)}")
        # identical response whether or not the account exists (prevents user enumeration)
        messages.success(request, "If that email is registered, a reset link has been sent.")
        return redirect("accounts:login")
    return render(request, "accounts/forgot.html", {"form": form})

@ratelimit("reset", limit=10, window=600)
def reset_password(request, token):
    try:
        data = signing.loads(token, salt="reset-password", max_age=3600)
        user = User.objects(id=data["uid"]).first()
        if not user or user.password_hash[-16:] != data["h"]:
            raise signing.BadSignature("used")
    except signing.BadSignature:
        return render(request, "accounts/message.html", {"title": "Link invalid", "ok": False,
                      "text": "This reset link is invalid, expired or already used."})
    form = ResetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user.set_password(form.cleaned_data["password"]); user.save()
        messages.success(request, "Password updated. Please log in.")
        return redirect("accounts:login")
    return render(request, "accounts/forgot.html", {"form": form, "reset": True})
