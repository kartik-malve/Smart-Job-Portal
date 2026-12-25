from datetime import datetime
from django.shortcuts import render
from candidates.models import CandidateProfile
from core.decorators import role_required
from core.utils import get_or_404, paginate
from jobs.models import Job
from resumes.models import Resume
from .engine import match_one, rank_jobs

def latest_verified_resume(profile):
    return Resume.objects(candidate=profile, verified=True).order_by("-uploaded_at").first()

@role_required("candidate")
def recommended(request):
    profile = CandidateProfile.objects(user=request.portal_user).first()
    jobs = Job.objects(status="open", deadline__gte=datetime.utcnow())
    ranked = rank_jobs(profile, jobs, latest_verified_resume(profile))
    page = paginate(request, ranked, 6)
    has_data = bool(profile.skills or profile.objective)
    return render(request, "recommendations/recommended.html", {"page": page, "has_data": has_data})

@role_required("candidate")
def job_match(request, job_id):
    profile = CandidateProfile.objects(user=request.portal_user).first()
    job = get_or_404(Job, job_id)
    return render(request, "recommendations/match.html",
                  {"job": job, "m": match_one(profile, job, latest_verified_resume(profile))})
