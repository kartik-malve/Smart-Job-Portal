import re
from datetime import datetime
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from applications.models import Application
from candidates.models import CandidateProfile
from companies.models import Company
from core.decorators import role_required
from core.utils import get_or_404, paginate
from recommendations.engine import match_one
from recommendations.views import latest_verified_resume
from recruiters.models import RecruiterProfile
from .forms import JobForm
from .models import EMPLOYMENT_TYPES, WORK_MODES, Job, SavedJob
from .services import notify_matching_candidates

def search_jobs(params):
    qs = Job.objects(status="open", deadline__gte=datetime.utcnow())
    q, company, skill = (params.get(k, "").strip() for k in ("q", "company", "skill"))
    if q:
        qs = qs.filter(title__icontains=q)
    if company:
        ids = list(Company.objects(name__icontains=company).scalar("id"))
        qs = qs.filter(company__in=ids)
    if skill:
        qs = qs.filter(required_skills__icontains=skill.lower())
    if params.get("location", "").strip():
        qs = qs.filter(location__icontains=params["location"].strip())
    if params.get("salary", "").isdigit():
        qs = qs.filter(salary_max__gte=int(params["salary"]))
    if params.get("experience", "").isdigit():
        qs = qs.filter(experience_min__lte=int(params["experience"]))
    if params.get("type") in dict(EMPLOYMENT_TYPES):
        qs = qs.filter(employment_type=params["type"])
    if params.get("mode") in dict(WORK_MODES):
        qs = qs.filter(work_mode=params["mode"])
    return qs.order_by("-created_at")

def job_list(request):
    page = paginate(request, search_jobs(request.GET), 8)
    saved = set()
    if request.portal_user and request.portal_user.role == "candidate":
        prof = CandidateProfile.objects(user=request.portal_user).first()
        saved = {str(j) for j in SavedJob.objects(candidate=prof).scalar("job")}
    qs = request.GET.copy(); qs.pop("page", None)
    return render(request, "jobs/list.html", {"page": page, "saved": saved, "querystring": qs.urlencode(),
                  "types": EMPLOYMENT_TYPES, "modes": WORK_MODES, "params": request.GET})

def job_detail(request, pk):
    job = get_or_404(Job, pk)
    u = request.portal_user
    ctx = {"job": job, "match": None, "applied": None, "is_saved": False}
    if u and u.role == "candidate":
        prof = CandidateProfile.objects(user=u).first()
        ctx["match"] = match_one(prof, job, latest_verified_resume(prof))
        ctx["applied"] = Application.objects(candidate=prof, job=job).first()
        ctx["is_saved"] = SavedJob.objects(candidate=prof, job=job).first() is not None
    if job.status == "draft" and not (u and (u.role == "admin" or (u.role == "recruiter" and job.recruiter.id == u.id))):
        raise Http404("Job not found")
    return render(request, "jobs/detail.html", ctx)

def _approved_rp(request):
    rp = RecruiterProfile.objects(user=request.portal_user).first()
    if not rp.is_approved:
        messages.warning(request, "Your recruiter account must be approved by an administrator before you can post jobs.")
        return None
    return rp

def _job_initial(j):
    return {"title": j.title, "category": j.category, "description": j.description,
            "responsibilities": j.responsibilities, "required_skills": ", ".join(j.required_skills),
            "preferred_skills": ", ".join(j.preferred_skills), "qualification": j.qualification,
            "experience_min": j.experience_min, "experience_max": j.experience_max,
            "employment_type": j.employment_type, "salary_min": j.salary_min, "salary_max": j.salary_max,
            "location": j.location, "work_mode": j.work_mode, "deadline": j.deadline.date(),
            "vacancies": j.vacancies, "status": j.status}

def _apply_form(job, c):
    for k, v in c.items():
        if k == "deadline":
            v = datetime(v.year, v.month, v.day, 23, 59, 59)
        if k in ("salary_min", "salary_max", "experience_max") and v is None:
            v = 0
        setattr(job, k, v)

@role_required("recruiter")
def job_create(request):
    rp = _approved_rp(request)
    if rp is None:
        return redirect("recruiters:dashboard")
    if not rp.company:
        messages.warning(request, "Create your company profile first.")
        return redirect("companies:edit")
    form = JobForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        job = Job(company=rp.company, recruiter=request.portal_user)
        _apply_form(job, form.cleaned_data)
        job.save()
        if job.status == "open":
            notify_matching_candidates(job)
        messages.success(request, "Job posted successfully.")
        return redirect("jobs:manage")
    return render(request, "jobs/form.html", {"form": form, "title": "Post a new job"})

@role_required("recruiter")
def job_edit(request, pk):
    job = get_or_404(Job, pk, recruiter=request.portal_user)
    form = JobForm(request.POST or None, initial=_job_initial(job), editing=True)
    if request.method == "POST" and form.is_valid():
        _apply_form(job, form.cleaned_data); job.save()
        messages.success(request, "Job updated.")
        return redirect("jobs:manage")
    return render(request, "jobs/form.html", {"form": form, "title": "Edit job"})

@role_required("recruiter")
@require_POST
def job_delete(request, pk):
    job = get_or_404(Job, pk, recruiter=request.portal_user)
    job.delete()      # applications / saved jobs cascade
    messages.success(request, "Job deleted.")
    return redirect("jobs:manage")

@role_required("recruiter")
def manage(request):
    jobs = Job.objects(recruiter=request.portal_user).order_by("-created_at")
    rows = [(j, Application.objects(job=j).count()) for j in jobs]
    return render(request, "jobs/manage.html", {"rows": rows})

@role_required("candidate")
@require_POST
def toggle_save(request, pk):
    job = get_or_404(Job, pk)
    prof = CandidateProfile.objects(user=request.portal_user).first()
    existing = SavedJob.objects(candidate=prof, job=job).first()
    if existing:
        existing.delete(); saved = False
    else:
        SavedJob(candidate=prof, job=job).save(); saved = True
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"saved": saved})
    return redirect(request.META.get("HTTP_REFERER") or "jobs:list")

@role_required("candidate")
def saved_list(request):
    prof = CandidateProfile.objects(user=request.portal_user).first()
    saved = SavedJob.objects(candidate=prof).order_by("-created_at")
    return render(request, "jobs/saved.html", {"jobs": [s.job for s in saved]})
