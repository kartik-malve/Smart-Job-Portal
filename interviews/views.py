from datetime import datetime
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from applications.models import Application
from applications.services import change_status
from candidates.models import CandidateProfile
from core.decorators import role_required
from core.emailing import send_email
from core.utils import get_or_404
from notifications.models import notify
from .forms import InterviewForm
from .models import Interview

def _mail(iv, updated=False):
    app = iv.application
    verb = "updated" if updated else "scheduled"
    send_email(iv.candidate.user.email, f"Interview {verb}: {app.job.title}",
               f"Hello {iv.candidate.full_name},\n\nYour {iv.get_interview_type_display()} interview for '{app.job.title}' at "
               f"{app.job.company.name} has been {verb}.\n\nWhen: {iv.scheduled_at:%A, %d %B %Y at %I:%M %p}\n"
               f"Meeting link: {iv.meeting_link or 'N/A'}\nInstructions: {iv.instructions or 'None'}\n\nGood luck!")

@role_required("recruiter")
def schedule(request, app_id):
    app = get_or_404(Application, app_id)
    if app.job.recruiter.id != request.portal_user.id:
        raise PermissionDenied()
    if app.status in ("withdrawn", "rejected"):
        messages.error(request, "Cannot schedule an interview for this application.")
        return redirect("applications:detail", pk=app_id)
    form = InterviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        iv = Interview(application=app, candidate=app.candidate, recruiter=request.portal_user, **form.cleaned_data).save()
        change_status(app, "interview_scheduled", request.portal_user, "Interview scheduled")
        notify(app.candidate.user, f"Interview scheduled for '{app.job.title}' on {iv.scheduled_at:%d %b %Y, %I:%M %p}.", "interview", "/interviews/mine/")
        _mail(iv)
        messages.success(request, "Interview scheduled and candidate notified.")
        return redirect("interviews:manage")
    return render(request, "interviews/form.html", {"form": form, "app": app, "title": "Schedule interview"})

@role_required("recruiter")
def edit(request, pk):
    iv = get_or_404(Interview, pk, recruiter=request.portal_user)
    form = InterviewForm(request.POST or None, initial={f: getattr(iv, f) for f in ("scheduled_at", "interview_type", "meeting_link", "instructions")})
    if request.method == "POST" and form.is_valid():
        for k, v in form.cleaned_data.items():
            setattr(iv, k, v)
        iv.save()
        notify(iv.candidate.user, f"Interview for '{iv.application.job.title}' was updated: {iv.scheduled_at:%d %b %Y, %I:%M %p}.", "interview", "/interviews/mine/")
        _mail(iv, updated=True)
        messages.success(request, "Interview updated and candidate notified.")
        return redirect("interviews:manage")
    return render(request, "interviews/form.html", {"form": form, "app": iv.application, "title": "Update interview"})

@role_required("recruiter")
def manage(request):
    return render(request, "interviews/manage.html", {"interviews": Interview.objects(recruiter=request.portal_user).order_by("scheduled_at"), "now": datetime.now()})

@role_required("candidate")
def mine(request):
    prof = CandidateProfile.objects(user=request.portal_user).first()
    now = datetime.now()
    return render(request, "interviews/mine.html", {
        "upcoming": Interview.objects(candidate=prof, scheduled_at__gte=now).order_by("scheduled_at"),
        "past": Interview.objects(candidate=prof, scheduled_at__lt=now).order_by("-scheduled_at")})
