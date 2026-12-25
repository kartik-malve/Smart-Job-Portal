from django.http import JsonResponse
from django.shortcuts import render
from core.decorators import role_required
from .services import admin_stats, recruiter_stats

@role_required("recruiter")
def recruiter_page(request):
    return render(request, "analytics/recruiter.html", {"s": recruiter_stats(request.portal_user)})

@role_required("recruiter")
def recruiter_api(request):
    return JsonResponse(recruiter_stats(request.portal_user))

@role_required("admin")
def admin_api(request):
    return JsonResponse(admin_stats())
