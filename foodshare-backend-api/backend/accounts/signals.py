from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver
from django.utils import timezone

from .models import LoginAttempt, UserSession


def _ip(request):
    return request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip() or None


@receiver(user_logged_in)
def track_login(sender, request, user, **kwargs):
    LoginAttempt.objects.create(user=user, email=user.email, successful=True, ip_address=_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", ""))
    if request.session.session_key:
        UserSession.objects.update_or_create(session_key=request.session.session_key, defaults={"user": user, "ip_address": _ip(request), "user_agent": request.META.get("HTTP_USER_AGENT", ""), "revoked_at": None, "last_seen": timezone.now()})


@receiver(user_login_failed)
def track_failed_login(sender, credentials, request, **kwargs):
    LoginAttempt.objects.create(email=str(credentials.get("email", credentials.get("username", ""))).lower(), successful=False, failure_reason="Invalid credentials", ip_address=_ip(request) if request else None, user_agent=request.META.get("HTTP_USER_AGENT", "") if request else "")
