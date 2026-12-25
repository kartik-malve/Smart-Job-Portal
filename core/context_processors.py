def portal(request):
    user = getattr(request, "portal_user", None)
    unread = 0
    if user:
        from notifications.models import unread_count
        unread = unread_count(user)
    return {"current_user": user, "unread_count": unread}
