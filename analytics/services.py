"""Analytics computed from live MongoDB data (aggregation pipelines + pandas for time series)."""
from collections import Counter
import pandas as pd
from accounts.models import User
from applications.models import Application
from companies.models import Company
from jobs.models import Job

def _group_count(qs, field):
    return {r["_id"]: r["n"] for r in qs.aggregate([{"$group": {"_id": "$" + field, "n": {"$sum": 1}}}])}

def monthly_trend(dates, months=6):
    dates = list(dates)
    if not dates:
        return {"labels": [], "values": []}
    s = pd.to_datetime(pd.Series(dates)).dt.to_period("M").value_counts().sort_index()
    full = pd.period_range(end=pd.Timestamp.now().to_period("M"), periods=months, freq="M")
    s = s.reindex(full, fill_value=0)
    return {"labels": [str(p) for p in s.index], "values": [int(v) for v in s.values]}

def recruiter_stats(user):
    jobs = list(Job.objects(recruiter=user))
    ids = [j.id for j in jobs]
    apps = Application.objects(job__in=ids)
    by_job = _group_count(apps, "job")
    by_status = _group_count(apps, "status")
    total = sum(by_status.values())
    selected = by_status.get("selected", 0)
    return {
        "total_jobs": len(jobs), "active_jobs": sum(1 for j in jobs if j.is_open),
        "total_applications": total,
        "shortlisted": by_status.get("shortlisted", 0), "rejected": by_status.get("rejected", 0),
        "selected": selected,
        "conversion_rate": round(selected * 100 / total, 1) if total else 0.0,
        "per_job": [{"title": j.title, "count": by_job.get(j.id, 0)} for j in jobs],
        "by_status": by_status,
    }

def admin_stats():
    jobs = Job.objects
    users = User.objects
    skills = Counter()
    for r in jobs.aggregate([{"$unwind": "$required_skills"}, {"$group": {"_id": "$required_skills", "n": {"$sum": 1}}}]):
        skills[r["_id"]] = r["n"]
    cat_by_job = {j.id: j.category for j in jobs.only("category")}
    cats = Counter()
    for job_id, n in _group_count(Application.objects, "job").items():
        cats[cat_by_job.get(job_id, "Other")] += n
    return {
        "candidates": users(role="candidate").count(), "recruiters": users(role="recruiter").count(),
        "companies": Company.objects.count(), "jobs": jobs.count(), "active_jobs": sum(1 for j in jobs.only("status", "deadline") if j.is_open),
        "applications": Application.objects.count(), "shortlisted": Application.objects(status="shortlisted").count(),
        "pending_recruiters": 0,
        "registration_trend": monthly_trend(users.scalar("created_at")),
        "job_trend": monthly_trend(jobs.scalar("created_at")),
        "popular_skills": [{"skill": k, "count": v} for k, v in skills.most_common(8)],
        "applications_by_category": [{"category": k, "count": v} for k, v in cats.most_common()],
        "employment_types": _group_count(jobs, "employment_type"),
    }
