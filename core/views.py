import os
from datetime import datetime
from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.utils._os import safe_join
from accounts.models import User
from candidates.models import CandidateProfile
from companies.models import Company
from jobs.models import Job
from applications.models import Application
from .emailing import send_email
from .forms import PortalForm
from django import forms

class ContactForm(PortalForm):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    message = forms.CharField(widget=forms.Textarea(attrs={"rows": 5}), max_length=2000)

def landing(request):
    now = datetime.utcnow()
    open_jobs = Job.objects(status="open", deadline__gte=now)
    stats = {
        "jobs": open_jobs.count(),
        "companies": Company.objects.count(),
        "candidates": User.objects(role="candidate").count(),
        "applications": Application.objects.count(),
    }
    featured = list(open_jobs.order_by("-created_at")[:6])
    return render(request, "core/landing.html", {"stats": stats, "featured": featured})

def about(request):
    return render(request, "core/about.html")

def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        send_email(settings.DEFAULT_FROM_EMAIL, f"Contact form: {d['name']}", f"From: {d['email']}\n\n{d['message']}")
        messages.success(request, "Thanks! Your message has been sent.")
        return redirect("core:contact")
    return render(request, "core/contact.html", {"form": form})

def dashboard_redirect(request):
    u = request.portal_user
    if not u:
        return redirect("accounts:login")
    return redirect({"candidate": "candidates:dashboard", "recruiter": "recruiters:dashboard",
                     "admin": "adminpanel:dashboard"}[u.role])

PUBLIC_DIRS = ("profiles", "companies")   # resumes are NEVER served from here

def public_media(request, path):
    top = path.split("/")[0]
    if top not in PUBLIC_DIRS:
        raise Http404()
    try:
        full = safe_join(settings.MEDIA_ROOT, path)
    except Exception:
        raise Http404()
    if not os.path.isfile(full):
        raise Http404()
    return FileResponse(open(full, "rb"))

def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)

def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)

def error_500(request):
    return render(request, "errors/500.html", status=500)
