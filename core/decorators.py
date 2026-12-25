from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import urlencode

def role_required(*roles):
    """Role-based access control. Anonymous -> login page; wrong role -> HTTP 403."""
    def deco(view):
        @wraps(view)
        def wrapper(request, *a, **kw):
            user = request.portal_user
            if not user:
                return redirect(f"{reverse('accounts:login')}?{urlencode({'next': request.path})}")
            if user.role not in roles:
                raise PermissionDenied("You do not have access to this page.")
            return view(request, *a, **kw)
        return wrapper
    return deco

def login_required(view):
    return role_required("candidate", "recruiter", "admin")(view)
