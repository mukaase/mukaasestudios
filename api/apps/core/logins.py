"""Slow down password guessing in the admin, which Wagtail doesn't limit itself."""

from datetime import timedelta

from django.utils import timezone

from .models import FailedLogin
from .visitors import get_ip_hash

MAX_FAILURES = 10
PERIOD = timedelta(minutes=15)


def is_locked_out(request) -> bool:
    recent = FailedLogin.objects.filter(
        ip_hash=get_ip_hash(request), created_at__gt=timezone.now() - PERIOD
    )
    return recent.count() >= MAX_FAILURES


def record_failed_login(request) -> None:
    FailedLogin.objects.filter(created_at__lte=timezone.now() - PERIOD).delete()
    FailedLogin.objects.create(ip_hash=get_ip_hash(request))


def forget_failed_logins(request) -> None:
    FailedLogin.objects.filter(ip_hash=get_ip_hash(request)).delete()
