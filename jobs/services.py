from datetime import datetime
from candidates.models import CandidateProfile
from notifications.models import notify
from recommendations.engine import rank_jobs

def notify_matching_candidates(job, min_score=60, cap=50):
    """Tell candidates sharing skills with a new job that it matches them (real scores only)."""
    cands = list(CandidateProfile.objects(skills__in=job.required_skills)[:200])
    sent = 0
    for c in cands:
        ranked = rank_jobs(c, [job])
        if ranked and ranked[0][1]["score"] >= min_score:
            notify(c.user, f"New job matches you ({ranked[0][1]['score']:.0f}%): {job.title}", "recommendation", f"/jobs/{job.id}/")
            sent += 1
            if sent >= cap:
                break
    return sent
