import pytest
from django.core import mail

from apps.inquiries.notifications import send_inquiry_email
from apps.services.tests.factories import ServiceFactory

from .factories import InquiryFactory

pytestmark = pytest.mark.django_db


def test_email_with_every_detail():
    inquiry = InquiryFactory(
        whatsapp="233241234567",
        company="Ama & Co",
        service=ServiceFactory(name="Brand identity"),
        budget_range="2000_5000",
        timeline="within_a_month",
        source="tiktok",
        message="We're opening a second shop.\nCan you help?",
    )

    assert send_inquiry_email(inquiry)

    [email] = mail.outbox
    assert email.subject == "New enquiry: Ama Mensah, Brand identity"
    assert email.to == ["studio@example.com"]
    assert email.reply_to == ["ama@example.com"]
    assert email.body == (
        "Name:      Ama Mensah\n"
        "Email:     ama@example.com\n"
        "WhatsApp:  233241234567\n"
        "Company:   Ama & Co\n"
        "Service:   Brand identity\n"
        "Budget:    GHS 2,000–5,000\n"
        "Timeline:  Within a month\n"
        "Found us:  TikTok\n"
        "\n"
        "We're opening a second shop.\n"
        "Can you help?\n"
        "\n"
        "Reply on WhatsApp: https://wa.me/233241234567?text=Hi%20Ama%2C%20thanks%20"
        "for%20getting%20in%20touch%20with%20Mukaase%20Studios.\n"
        f"Open in the admin: https://api.example.com/admin/inquiries/edit/{inquiry.pk}/"
    )


def test_email_leaves_out_what_was_not_given():
    send_inquiry_email(InquiryFactory())

    [email] = mail.outbox
    assert email.subject == "New enquiry: Ama Mensah, Not sure yet"
    for label in ["WhatsApp", "Company", "Found us"]:
        assert label not in email.body


def test_no_reply_address_with_only_whatsapp():
    send_inquiry_email(InquiryFactory(email="", whatsapp="233241234567"))

    assert mail.outbox[0].reply_to == []


def test_line_breaks_in_a_name_cannot_break_the_email(client):
    client.post(
        "/api/v1/inquiries/",
        {
            "name": "Ama\r\nBcc: victim@example.com",
            "email": "ama@example.com",
            "message": "We're opening a second shop.",
        },
        content_type="application/json",
    )

    [email] = mail.outbox
    assert email.subject == "New enquiry: Ama Bcc: victim@example.com, Not sure yet"
    assert email.recipients() == ["studio@example.com"]


def test_nobody_to_notify(settings, caplog):
    settings.INQUIRY_NOTIFICATION_EMAILS = []

    assert not send_inquiry_email(InquiryFactory())
    assert "INQUIRY_NOTIFICATION_EMAILS is empty" in caplog.text
