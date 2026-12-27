from datetime import timedelta

from django.utils import timezone
from rest_framework.throttling import BaseThrottle

from apps.core.visitors import get_ip_hash

from .models import Inquiry


class InquiryThrottle(BaseThrottle):
    """Limit saved enquiries per visitor.

    Counts rows instead of requests, so mistakes in the form don't use up the limit,
    and every server process sees the same count.
    """

    limit = 5
    period = timedelta(hours=1)

    def allow_request(self, request, view):
        self.now = timezone.now()
        recent = (
            Inquiry.objects.filter(
                ip_hash=get_ip_hash(request),
                created_at__gt=self.now - self.period,
            )
            .order_by("-created_at")
            .values_list("created_at", flat=True)[: self.limit]
        )
        self.recent = list(recent)
        return len(self.recent) < self.limit

    def wait(self):
        """Seconds until the oldest counted enquiry stops counting."""
        return (self.recent[-1] + self.period - self.now).total_seconds()
