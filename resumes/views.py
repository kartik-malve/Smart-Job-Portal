import os
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from candidates.models import CandidateProfile
from core.decorators import login_required, role_required
from core.utils import get_or_404, parse_lines, parse_list, store_upload
from recommendations.analysis import analyze_resume
from applications.models import Application
from jobs.models import Job
from .forms import ReviewForm, UploadForm
from .models import Resume
from .parser import extract_text, parse_resume

def _profile(request):
    return CandidateProfile.objects(user=request.portal_user).first()

@role_required("candidate")
def resume_list(request):
    profile = _profile(request)
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        f = form.cleaned_data["file"]
        rel = store_upload(f, "resumes", form.ext)
        resume = Resume(candidate=profile, file_path=rel, original_name=os.path.basename(f.name)[:200],
                        file_type=form.ext, size=f.size)
        try:
            resume.raw_text = extract_text(os.path.join(settings.MEDIA_ROOT, rel), form.ext)
            resume.parsed_data = parse_resume(resume.raw_text)
            if not resume.raw_text.strip():
                messages.warning(request, "No text could be read (scanned PDF?). Please fill in the details manually.")
        except Exception:
            messages.warning(request, "Automatic extraction failed. Please fill in the details manually.")
        resume.save()
        return redirect("resumes:review", pk=str(resume.id))
    return render(request, "resumes/list.html", {"form": form, "resumes": Resume.objects(candidate=profile).order_by("-uploaded_at")})

@role_required("candidate")
def review(request, pk):
    profile = _profile(request)
    resume = get_or_404(Resume, pk, candidate=profile)
    d = resume.parsed_data or {}
    initial = {"name": d.get("name", ""), "email": d.get("email", ""), "phone": d.get("phone", ""),
               "education": "\n".join(d.get("education", [])), "skills": ", ".join(d.get("skills", [])),
               "experience": "\n".join(d.get("experience", [])), "projects": "\n".join(d.get("projects", [])),
               "certifications": "\n".join(d.get("certifications", []))}
    form = ReviewForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        c = form.cleaned_data
        resume.parsed_data = {"name": c["name"], "email": c["email"], "phone": c["phone"],
                              "education": parse_lines(c["education"]), "skills": parse_list(c["skills"]),
                              "experience": parse_lines(c["experience"]), "projects": parse_lines(c["projects"]),
                              "certifications": parse_lines(c["certifications"])}
        resume.verified = True
        resume.save()
        if c["add_to_profile"]:
            profile.skills = sorted(set(profile.skills) | set(resume.parsed_data["skills"]))
            profile.certifications = list(dict.fromkeys(profile.certifications + resume.parsed_data["certifications"]))
            profile.save()
        messages.success(request, "Resume details verified and saved.")
        return redirect("resumes:list")
    return render(request, "resumes/review.html", {"form": form, "resume": resume})

@role_required("candidate")
def analysis(request):
    profile = _profile(request)
    resumes = Resume.objects(candidate=profile).order_by("-uploaded_at")
    jobs = Job.objects(status="open").order_by("-created_at")[:100]
    ctx = {"resumes": resumes, "jobs": jobs, "result": None}
    rid, jid = request.GET.get("resume"), request.GET.get("job")
    if rid:
        resume = get_or_404(Resume, rid, candidate=profile)
        job = get_or_404(Job, jid) if jid else None
        ctx.update(result=analyze_resume(resume, profile, job), selected=resume, selected_job=job)
    return render(request, "resumes/analysis.html", ctx)

@role_required("candidate")
def delete(request, pk):
    resume = get_or_404(Resume, pk, candidate=_profile(request))
    if request.method == "POST":
        try:
            os.remove(os.path.join(settings.MEDIA_ROOT, resume.file_path))
        except OSError:
            pass
        resume.delete()
        messages.success(request, "Resume deleted.")
    return redirect("resumes:list")

@login_required
def download(request, pk):
    """Authorised download only: owner, an admin, or a recruiter who received an application with it."""
    resume = get_or_404(Resume, pk)
    user = request.portal_user
    allowed = False
    if user.role == "admin":
        allowed = True
    elif user.role == "candidate":
        allowed = resume.candidate.user.id == user.id
    elif user.role == "recruiter":
        my_jobs = Job.objects(recruiter=user).scalar("id")
        allowed = Application.objects(candidate=resume.candidate, job__in=list(my_jobs)).first() is not None
    if not allowed:
        raise PermissionDenied()
    path = os.path.join(settings.MEDIA_ROOT, resume.file_path)
    if not os.path.isfile(path):
        raise Http404()
    return FileResponse(open(path, "rb"), as_attachment=True, filename=resume.original_name or f"resume.{resume.file_type}")
