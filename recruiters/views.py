from django.contrib import messages
from django.shortcuts import redirect, render
from applications.models import Application
from candidates.models import CandidateProfile
from core.decorators import role_required
from core.utils import get_or_404, paginate
from jobs.models import Job
from resumes.models import Resume
from .forms import RecruiterProfileForm
from .models import RecruiterProfile

def get_rp(request):
    return RecruiterProfile.objects(user=request.portal_user).first()

@role_required("recruiter")
def dashboard(request):
    rp = get_rp(request)
    jobs = Job.objects(recruiter=request.portal_user)
    job_ids = list(jobs.scalar("id"))
    apps = Application.objects(job__in=job_ids)
    return render(request, "recruiters/dashboard.html", {
        "rp": rp, "job_count": jobs.count(), "app_count": apps.count(),
        "shortlisted": apps.filter(status="shortlisted").count(),
        "recent": apps.order_by("-applied_at")[:6]})

@role_required("recruiter")
def profile(request):
    rp = get_rp(request)
    form = RecruiterProfileForm(request.POST or None, initial={"full_name": rp.full_name, "phone": rp.phone, "designation": rp.designation})
    if request.method == "POST" and form.is_valid():
        for k, v in form.cleaned_data.items():
            setattr(rp, k, v)
        rp.save()
        request.portal_user.full_name = rp.full_name; request.portal_user.save()
        messages.success(request, "Profile updated.")
        return redirect("recruiters:profile")
    return render(request, "recruiters/profile.html", {"form": form, "rp": rp})

@role_required("recruiter")
def candidate_search(request):
    if not get_rp(request).is_approved:
        messages.warning(request, "Candidate search is available after an administrator approves your account.")
        return redirect("recruiters:dashboard")
    qs = CandidateProfile.objects
    skill, loc, exp = (request.GET.get(k, "").strip() for k in ("skill", "location", "min_exp"))
    if skill:
        qs = qs.filter(skills__icontains=skill.lower())
    if loc:
        qs = qs.filter(location__icontains=loc)
    if exp.replace(".", "", 1).isdigit():
        qs = qs.filter(experience_years__gte=float(exp))
    return render(request, "recruiters/candidates.html", {"page": paginate(request, qs.order_by("-updated_at"), 10)})

@role_required("recruiter")
def candidate_detail(request, pk):
    if not get_rp(request).is_approved:
        return redirect("recruiters:dashboard")
    c = get_or_404(CandidateProfile, pk)
    job_ids = list(Job.objects(recruiter=request.portal_user).scalar("id"))
    applied = Application.objects(candidate=c, job__in=job_ids).first() is not None
    resumes = Resume.objects(candidate=c, verified=True)
    return render(request, "recruiters/candidate_detail.html", {"c": c, "resumes": resumes, "applied": applied})
