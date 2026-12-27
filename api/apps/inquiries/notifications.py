import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.urls import reverse

logger = logging.getLogger(__name__)


def send_inquiry_email(inquiry) -> bool:
    """Tell the studio about a new enquiry. Returns whether the email was sent.

    Never raises: the enquiry is already saved, and the visitor shouldn't see an
    error because of our email.
    """
    if not settings.INQUIRY_NOTIFICATION_EMAILS:
        logger.error("INQUIRY_NOTIFICATION_EMAILS is empty, so no email was sent")
        return False
    try:
        EmailMessage(
            subject=f"New enquiry: {inquiry.name}, {inquiry.service_name}",
            body=build_body(inquiry),
            to=settings.INQUIRY_NOTIFICATION_EMAILS,
            reply_to=[inquiry.email] if inquiry.email else None,
        ).send()
    except Exception:
        logger.exception("Could not send the email for enquiry %s", inquiry.pk)
        return False
    return True


def build_body(inquiry) -> str:
    details = [
        ("Name", inquiry.name),
        ("Email", inquiry.email),
        ("WhatsApp", inquiry.whatsapp),
        ("Company", inquiry.company),
        ("Service", inquiry.service_name),
        ("Budget", inquiry.get_budget_range_display()),
        ("Timeline", inquiry.get_timeline_display()),
        ("Found us", inquiry.get_source_display()),
    ]
    lines = [f"{label + ':':<11}{value}" for label, value in details if value]
    lines += ["", inquiry.message, ""]
    if inquiry.whatsapp:
        lines.append(f"Reply on WhatsApp: {inquiry.whatsapp_reply_url}")
    admin_path = reverse("inquiries:edit", args=[inquiry.pk])
    lines.append(f"Open in the admin: {settings.WAGTAILADMIN_BASE_URL}{admin_path}")
    return "\n".join(lines)
