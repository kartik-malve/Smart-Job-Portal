from datetime import datetime
from django.contrib import messages
from django.shortcuts import redirect, render
from applications.models import Application, STATUSES
from core.decorators import role_required
from core.utils import parse_lines, parse_list, store_upload
from interviews.models import Interview
from jobs.models import Job
from notifications.models import Notification
from recommendations.engine import rank_jobs
from recommendations.views import latest_verified_resume
from .forms import ProfileForm
from .models import CandidateProfile

def _split(line, n):
    parts = [p.strip() for p in line.split("|")]
    return (parts + [""] * n)[:n]

def _entries(text, keys):
    return [dict(zip(keys, _split(l, len(keys)))) for l in parse_lines(text)]

def _to_text(entries, keys):
    return "\n".join(" | ".join(e.get(k, "") for k in keys) for e in entries)

@role_required("candidate")
def dashboard(request):
    profile = CandidateProfile.objects(user=request.portal_user).first()
    apps = Application.objects(candidate=profile)
    counts = {key: apps.filter(status=key).count() for key, _ in STATUSES}
    interviews = Interview.objects(candidate=profile, scheduled_at__gte=datetime.utcnow()).order_by("scheduled_at")[:3]
    jobs = Job.objects(status="open", deadline__gte=datetime.utcnow())
    top = rank_jobs(profile, jobs, latest_verified_resume(profile))[:3] if (profile.skills or profile.objective) else []
    return render(request, "candidates/dashboard.html", {
        "profile": profile, "completion": profile.completion(), "total_apps": apps.count(), "counts": counts,
        "interviews": interviews, "top_jobs": top,
        "notes": Notification.objects(user=request.portal_user).order_by("-created_at")[:5]})

@role_required("candidate")
def profile_edit(request):
    p = CandidateProfile.objects(user=request.portal_user).first()
    initial = {"full_name": p.full_name, "phone": p.phone, "location": p.location, "objective": p.objective,
               "highest_education": p.highest_education, "college_name": p.college_name,
               "graduation_year": p.graduation_year, "education": _to_text(p.education, ["degree", "college", "year"]),
               "skills": ", ".join(p.skills), "soft_skills": ", ".join(p.soft_skills),
               "experience_years": p.experience_years,
               "experience": _to_text(p.experience, ["title", "company", "duration", "description"]),
               "internships": _to_text(p.internships, ["title", "company", "duration", "description"]),
               "certifications": "\n".join(p.certifications), "projects": _to_text(p.projects, ["name", "description"]),
               "linkedin": p.linkedin, "github": p.github, "portfolio": p.portfolio}
    form = ProfileForm(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        c = form.cleaned_data
        p.full_name, p.phone, p.location, p.objective = c["full_name"], c["phone"], c["location"], c["objective"]
        p.highest_education, p.college_name, p.graduation_year = c["highest_education"], c["college_name"], c["graduation_year"]
        p.education = _entries(c["education"], ["degree", "college", "year"])
        p.skills, p.soft_skills = parse_list(c["skills"]), parse_list(c["soft_skills"])
        p.experience_years = c["experience_years"] or 0
        p.experience = _entries(c["experience"], ["title", "company", "duration", "description"])
        p.internships = _entries(c["internships"], ["title", "company", "duration", "description"])
        p.certifications = parse_lines(c["certifications"])
        p.projects = _entries(c["projects"], ["name", "description"])
        p.linkedin, p.github, p.portfolio = c["linkedin"], c["github"], c["portfolio"]
        if c.get("photo"):
            p.photo = store_upload(c["photo"], "profiles", form.photo_ext)
        p.save()
        request.portal_user.full_name = p.full_name
        request.portal_user.save()
        messages.success(request, "Profile updated.")
        return redirect("candidates:profile")
    return render(request, "candidates/profile.html", {"form": form, "profile": p, "completion": p.completion()})
