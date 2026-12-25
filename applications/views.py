from datetime import datetime
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from mongoengine.errors import NotUniqueError
from candidates.models import CandidateProfile
from core.decorators import role_required
from core.utils import get_or_404, paginate
from interviews.models import Interview
from jobs.models import Job
from notifications.models import notify
from recommendations.engine import match_one
from recommendations.views import latest_verified_resume
from resumes.models import Resume
from .forms import ApplyForm, NotesForm, StatusForm
from .models import STATUSES, WITHDRAWABLE, Application, ApplicationHistory
from .services import change_status

def _cprofile(request):
    return CandidateProfile.objects(user=request.portal_user).first()

@role_required("candidate")
def apply(request, job_id):
    job = get_or_404(Job, job_id)
    profile = _cprofile(request)
    if not job.is_open:
        messages.error(request, "This job is closed or past its deadline.")
        return redirect("jobs:detail", pk=job_id)
    if Application.objects(candidate=profile, job=job).first():
        messages.warning(request, "You have already applied for this job.")
        return redirect("applications:mine")
    resumes = Resume.objects(candidate=profile).order_by("-uploaded_at")
    form = ApplyForm(request.POST or None, resumes=resumes)
    if request.method == "POST" and form.is_valid():
        resume = get_or_404(Resume, form.cleaned_data["resume"], candidate=profile) if form.cleaned_data["resume"] else None
        score = match_one(profile, job, latest_verified_resume(profile))["score"]
        try:
            app = Application(candidate=profile, job=job, resume=resume, match_score=score,
                              cover_letter=form.cleaned_data["cover_letter"]).save()
        except NotUniqueError:
            messages.warning(request, "You have already applied for this job.")
            return redirect("applications:mine")
        ApplicationHistory(application=app, old_status="", new_status="applied", changed_by=request.portal_user, note="Application submitted").save()
        notify(request.portal_user, f"You applied for '{job.title}' at {job.company.name}.", "application", "/applications/mine/")
        notify(job.recruiter, f"New application from {profile.full_name} for '{job.title}'.", "application", f"/applications/{app.id}/")
        messages.success(request, "Application submitted successfully!")
        return redirect("applications:mine")
    return render(request, "applications/apply.html", {"form": form, "job": job})

@role_required("candidate")
def mine(request):
    apps = Application.objects(candidate=_cprofile(request)).order_by("-applied_at")
    rows = [(a, list(ApplicationHistory.objects(application=a).order_by("timestamp")), a.status in WITHDRAWABLE) for a in apps]
    return render(request, "applications/mine.html", {"rows": rows})

@role_required("candidate")
@require_POST
def withdraw(request, pk):
    app = get_or_404(Application, pk, candidate=_cprofile(request))
    if app.status not in WITHDRAWABLE:
        messages.error(request, "This application can no longer be withdrawn.")
    else:
        change_status(app, "withdrawn", request.portal_user, "Withdrawn by candidate")
        notify(app.job.recruiter, f"{app.candidate.full_name} withdrew their application for '{app.job.title}'.", "application")
        messages.success(request, "Application withdrawn.")
    return redirect("applications:mine")

@role_required("recruiter")
def recruiter_list(request):
    jobs = Job.objects(recruiter=request.portal_user)
    qs = Application.objects(job__in=list(jobs.scalar("id")))
    if request.GET.get("job"):
        qs = qs.filter(job=request.GET["job"]) if len(request.GET["job"]) == 24 else qs
    if request.GET.get("status") in dict(STATUSES):
        qs = qs.filter(status=request.GET["status"])
    qd = request.GET.copy(); qd.pop("page", None)
    return render(request, "applications/recruiter_list.html", {
        "page": paginate(request, qs.order_by("-match_score", "-applied_at"), 10),
        "jobs": jobs, "statuses": STATUSES, "params": request.GET, "querystring": qd.urlencode()})

def _owned(request, pk):
    app = get_or_404(Application, pk)
    if app.job.recruiter.id != request.portal_user.id:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied()
    return app

@role_required("recruiter")
def detail(request, pk):
    app = _owned(request, pk)
    m = match_one(app.candidate, app.job, latest_verified_resume(app.candidate))
    return render(request, "applications/detail.html", {
        "app": app, "c": app.candidate, "m": m,
        "history": ApplicationHistory.objects(application=app).order_by("timestamp"),
        "status_form": StatusForm(initial={"status": app.status if app.status in dict(StatusForm().fields["status"].choices) else "under_review"}),
        "notes_form": NotesForm(initial={"internal_notes": app.internal_notes}),
        "interviews": Interview.objects(application=app).order_by("scheduled_at")})

@role_required("recruiter")
@require_POST
def update_status(request, pk):
    app = _owned(request, pk)
    form = StatusForm(request.POST)
    if app.status == "withdrawn":
        messages.error(request, "Withdrawn applications cannot be changed.")
    elif form.is_valid():
        change_status(app, form.cleaned_data["status"], request.portal_user, form.cleaned_data["note"])
        messages.success(request, "Status updated.")
    else:
        messages.error(request, "Invalid status.")
    return redirect("applications:detail", pk=pk)

@role_required("recruiter")
@require_POST
def save_notes(request, pk):
    app = _owned(request, pk)
    form = NotesForm(request.POST)
    if form.is_valid():
        app.internal_notes = form.cleaned_data["internal_notes"]; app.save()
        messages.success(request, "Notes saved.")
    return redirect("applications:detail", pk=pk)
