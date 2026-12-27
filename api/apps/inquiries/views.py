import logging
from collections.abc import Mapping

from rest_framework import status
from rest_framework.exceptions import Throttled, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.visitors import get_ip_hash

from .notifications import send_inquiry_email
from .serializers import InquirySerializer
from .throttles import InquiryThrottle
from .turnstile import passes_turnstile

logger = logging.getLogger(__name__)

# Hidden on the form, so only bots fill it in. The name is one that browsers don't
# autofill, because a real visitor's enquiry would be lost without them knowing.
HONEYPOT_FIELD = "contact_time"


class InquiryCreateView(APIView):
    """Receives the "Start a project" form."""

    throttle_classes = [InquiryThrottle]

    def post(self, request):
        data = request.data if isinstance(request.data, Mapping) else {}
        if data.get(HONEYPOT_FIELD):
            logger.info("Enquiry ignored: the hidden field was filled in")
            return self.success()

        serializer = InquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Last, because a Turnstile token only works once: checking it before the
        # fields would make visitors redo the check after every mistake.
        if not passes_turnstile(data.get("turnstile_token")):
            raise ValidationError(
                {"turnstile_token": ["Please complete the human check and try again."]}
            )

        inquiry = serializer.save(
            ip_hash=get_ip_hash(request),
            user_agent=request.headers.get("User-Agent", "")[:300],
        )
        inquiry.email_sent = send_inquiry_email(inquiry)
        inquiry.save(update_fields=["email_sent"])
        return self.success()

    def success(self):
        return Response(
            {"message": "Thank you. We've got your message and will reply soon."},
            status=status.HTTP_201_CREATED,
        )

    def throttled(self, request, wait):
        error = Throttled(wait=wait)
        error.detail = "You've sent several messages already. Please try again later."
        raise error
