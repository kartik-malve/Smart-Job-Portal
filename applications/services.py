from datetime import datetime
from notifications.models import notify
from .models import STATUS_LABEL, Application, ApplicationHistory

def change_status(app, new_status, user, note=""):
    """Single place where status changes happen: updates the application, logs history, notifies."""
    old = app.status
    if old == new_status:
        return app
    app.status = new_status
    app.updated_at = datetime.utcnow()
    app.save()
    ApplicationHistory(application=app, old_status=old, new_status=new_status, changed_by=user, note=note).save()
    notify(app.candidate.user, f"Your application for '{app.job.title}' is now: {STATUS_LABEL[new_status]}",
           "status", "/applications/mine/")
    return app
