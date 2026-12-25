from accounts.models import User

class PortalAuthMiddleware:
    """Attach request.portal_user from the signed session. Suspended users are logged out."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.portal_user = None
        uid = request.session.get("uid")
        if uid:
            try:
                user = User.objects(id=uid).first()
            except Exception:
                user = None
            if user and user.is_active:
                request.portal_user = user
            else:
                request.session.flush()
        return self.get_response(request)
