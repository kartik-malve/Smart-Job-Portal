import csv
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from accounts.models import User
from analytics.services import admin_stats
from applications.models import Application, STATUSES
from companies.models import Company
from core.decorators import role_required
from core.utils import get_or_404, paginate
from jobs.models import Job
from notifications.models import notify
from recruiters.models import RecruiterProfile

admin_only = role_required("admin")

@admin_only
def dashboard(request):
    s = admin_stats()
    s["pending_recruiters"] = RecruiterProfile.objects(approval_status="pending").count()
    return render(request, "adminpanel/dashboard.html", {
        "s": s, "recent_users": User.objects.order_by("-created_at")[:6],
        "recent_jobs": Job.objects.order_by("-created_at")[:6],
        "recent_apps": Application.objects.order_by("-applied_at")[:6]})

@admin_only
def users(request):
    qs = User.objects
    role, q = request.GET.get("role", ""), request.GET.get("q", "").strip()
    if role in ("candidate", "recruiter", "admin"):
        qs = qs.filter(role=role)
    if q:
        qs = qs.filter(email__icontains=q.lower())
    rows = []
    page = paginate(request, qs.order_by("-created_at"), 12)
    for u in page:
        rp = RecruiterProfile.objects(user=u).first() if u.role == "recruiter" else None
        rows.append((u, rp))
    return render(request, "adminpanel/users.html", {"page": page, "rows": rows, "params": request.GET})

@admin_only
@require_POST
def toggle_user(request, pk):
    u = get_or_404(User, pk)
    if u.id == request.portal_user.id:
        messages.error(request, "You cannot suspend your own account.")
    else:
        u.is_active = not u.is_active; u.save()
        if u.role == "recruiter":
            RecruiterProfile.objects(user=u).update(set__approval_status="approved" if u.is_active else "suspended")
        messages.success(request, f"{u.email} is now {'active' if u.is_active else 'suspended'}.")
    return redirect(request.META.get("HTTP_REFERER") or "adminpanel:users")

@admin_only
@require_POST
def recruiter_decision(request, pk, decision):
    rp = get_or_404(RecruiterProfile, pk)
    if decision not in ("approve", "suspend"):
        return redirect("adminpanel:users")
    rp.approval_status = "approved" if decision == "approve" else "suspended"
    rp.save()
    if decision == "approve":
        notify(rp.user, "Your recruiter account has been approved. You can now post jobs.", "account", "/jobs/new/")
    messages.success(request, f"Recruiter {decision}d.")
    return redirect("adminpanel:users")

@admin_only
def companies(request):
    return render(request, "adminpanel/companies.html", {"page": paginate(request, Company.objects.order_by("-created_at"), 12)})

@admin_only
def jobs(request):
    qs = Job.objects
    if request.GET.get("q"):
        qs = qs.filter(title__icontains=request.GET["q"].strip())
    return render(request, "adminpanel/jobs.html", {"page": paginate(request, qs.order_by("-created_at"), 12)})

@admin_only
@require_POST
def job_action(request, pk, action):
    job = get_or_404(Job, pk)
    if action == "close":
        job.status = "closed"; job.save(); messages.success(request, "Job closed.")
    elif action == "delete":
        job.delete(); messages.success(request, "Job deleted.")
    return redirect("adminpanel:jobs")

@admin_only
def applications(request):
    qs = Application.objects
    if request.GET.get("status") in dict(STATUSES):
        qs = qs.filter(status=request.GET["status"])
    return render(request, "adminpanel/applications.html", {"page": paginate(request, qs.order_by("-applied_at"), 12), "statuses": STATUSES, "params": request.GET})

@admin_only
def reports(request):
    s = admin_stats()
    return render(request, "adminpanel/reports.html", {"s": s})

@admin_only
def export_csv(request, kind):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{kind}.csv"'
    w = csv.writer(resp)
    if kind == "jobs":
        w.writerow(["title", "company", "location", "type", "status", "deadline", "applications"])
        for j in Job.objects:
            w.writerow([j.title, j.company.name, j.location, j.employment_type, j.status, j.deadline.date(), Application.objects(job=j).count()])
    elif kind == "users":
        w.writerow(["email", "name", "role", "verified", "active", "created"])
        for u in User.objects:
            w.writerow([u.email, u.full_name, u.role, u.is_verified, u.is_active, u.created_at.date()])
    else:
        return redirect("adminpanel:reports")
    return resp
