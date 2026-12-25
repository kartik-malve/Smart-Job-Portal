import logging
from django.conf import settings
from django.core.mail import send_mail

log = logging.getLogger(__name__)

def send_email(to, subject, body):
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [to], fail_silently=False)
        return True
    except Exception as exc:  # never break a user flow because SMTP failed
        log.warning("Email to %s failed: %s", to, exc)
        return False
