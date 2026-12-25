from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from core.decorators import login_required
from core.utils import get_or_404, paginate
from .models import Notification, unread_count

@login_required
def list_view(request):
    qs = Notification.objects(user=request.portal_user).order_by("-created_at")
    return render(request, "notifications/list.html", {"page": paginate(request, qs, 15)})

@login_required
@require_POST
def mark_read(request, pk):
    n = get_or_404(Notification, pk, user=request.portal_user)
    n.is_read = True; n.save()
    return redirect(n.link or "notifications:list")

@login_required
@require_POST
def mark_all(request):
    Notification.objects(user=request.portal_user, is_read=False).update(set__is_read=True)
    return redirect("notifications:list")

@login_required
def count(request):
    return JsonResponse({"unread": unread_count(request.portal_user)})
