import logging
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core import mail
from django.db import IntegrityError
from django.utils import timezone

from apps.inquiries.models import Inquiry
from apps.services.tests.factories import ServiceFactory

from .factories import InquiryFactory

pytestmark = pytest.mark.django_db

URL = "/api/v1/inquiries/"
SUCCESS = {"message": "Thank you. We've got your message and will reply soon."}
VALID = {
    "name": "Ama Mensah",
    "email": "ama@example.com",
    "message": "We're opening a second shop and need a brand.",
}


@pytest.fixture
def send(client):
    def send(data=VALID, **headers):
        return client.post(URL, data, content_type="application/json", headers=headers)

    return send


def test_complete_enquiry(send):
    service = ServiceFactory(slug="brand-identity")

    response = send(
        {
            **VALID,
            "whatsapp": "024 123 4567",
            "company": "Ama's Kitchenware",
            "service": "brand-identity",
            "budget_range": "2000_5000",
            "timeline": "within_a_month",
            "source": "instagram",
        },
        user_agent="Test browser",
    )

    assert (response.status_code, response.json()) == (201, SUCCESS)
    inquiry = Inquiry.objects.get()
    assert inquiry.name == "Ama Mensah"
    assert inquiry.email == "ama@example.com"
    assert inquiry.whatsapp == "233241234567"
    assert inquiry.company == "Ama's Kitchenware"
    assert inquiry.service == service
    assert inquiry.budget_range == "2000_5000"
    assert inquiry.timeline == "within_a_month"
    assert inquiry.message == VALID["message"]
    assert inquiry.source == "instagram"
    assert inquiry.status == "new"
    assert inquiry.user_agent == "Test browser"
    assert inquiry.email_sent


def test_blank_optional_fields_use_defaults(send):
    blanks = {
        "whatsapp": "",
        "company": "",
        "service": None,
        "budget_range": "",
        "timeline": None,
        "source": "",
    }

    assert send({**VALID, **blanks}).status_code == 201

    inquiry = Inquiry.objects.get()
    assert (inquiry.budget_range, inquiry.timeline) == ("not_sure", "flexible")
    assert inquiry.service is None
    assert (inquiry.whatsapp, inquiry.company, inquiry.source) == ("", "", "")


def test_whatsapp_alone_is_enough(send):
    data = {"name": "Ama", "whatsapp": "0241234567", "message": VALID["message"]}

    assert send(data).status_code == 201


def test_all_problems_are_reported_together(send):
    response = send({"message": "Too short"})

    assert response.status_code == 400
    assert response.json() == {
        "name": ["Tell us your name."],
        "message": ["Tell us a little more: at least 20 characters."],
        "contact": ["Add an email address or a WhatsApp number so we can reply."],
    }
    assert not Inquiry.objects.exists()
    assert not mail.outbox


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("name", "   "),
        ("name", "x" * 121),
        ("email", "ama@"),
        ("whatsapp", "call me"),
        ("company", "x" * 121),
        ("service", "unknown"),
        ("service", "hidden"),
        ("budget_range", "a lot"),
        ("timeline", "yesterday"),
        ("message", ""),
        ("message", "x" * 19),
        ("message", "x" * 3001),
        ("source", "radio"),
    ],
)
def test_each_rule(send, field, value):
    ServiceFactory(slug="hidden", is_active=False)

    response = send({**VALID, field: value})

    assert response.status_code == 400
    assert list(response.json()) == [field]
    assert not Inquiry.objects.exists()


@pytest.mark.parametrize("length", [20, 3000])
def test_message_length_limits_are_inclusive(send, length):
    assert send({**VALID, "message": "x" * length}).status_code == 201


@pytest.mark.parametrize("body", ["[]", '"text"', "{not json"])
def test_malformed_requests(send, body):
    assert send(body).status_code == 400


def test_visitors_cannot_set_private_fields(send):
    send({**VALID, "status": "won", "internal_notes": "Hi", "email_sent": False})

    inquiry = Inquiry.objects.get()
    assert (inquiry.status, inquiry.internal_notes) == ("new", "")
    assert inquiry.email_sent


def test_enquiries_cannot_be_read(client):
    InquiryFactory()

    assert client.get(URL).status_code == 405


def test_contact_details_are_enforced_by_the_database():
    with pytest.raises(IntegrityError):
        InquiryFactory(email="", whatsapp="")


# Hidden field


def test_hidden_field_looks_like_success_but_saves_nothing(send):
    response = send({**VALID, "contact_time": "9am"})

    assert (response.status_code, response.json()) == (201, SUCCESS)
    assert not Inquiry.objects.exists()
    assert not mail.outbox


def test_empty_hidden_field_is_fine(send):
    send({**VALID, "contact_time": ""})

    assert Inquiry.objects.exists()


# Limit


def test_sixth_enquiry_in_an_hour_is_refused(send):
    for _ in range(5):
        assert send().status_code == 201

    response = send()

    assert response.status_code == 429
    assert response.json() == {
        "detail": "You've sent several messages already. Please try again later."
    }
    assert 3500 < int(response["Retry-After"]) <= 3600
    assert Inquiry.objects.count() == 5


def test_mistakes_do_not_count_towards_the_limit(send):
    for _ in range(6):
        assert send({**VALID, "message": "Short"}).status_code == 400

    assert send().status_code == 201


def test_limit_resets_after_an_hour(send):
    for _ in range(5):
        send()
    Inquiry.objects.update(created_at=timezone.now() - timedelta(minutes=61))

    assert send().status_code == 201


def test_limit_is_per_visitor(client):
    for _ in range(5):
        client.post(URL, VALID, content_type="application/json")

    other = client.post(
        URL, VALID, content_type="application/json", REMOTE_ADDR="203.0.113.9"
    )

    assert other.status_code == 201


def test_a_made_up_address_does_not_avoid_the_limit(send):
    for number in range(5):
        send(x_forwarded_for=f"203.0.113.{number}")

    assert send(x_forwarded_for="203.0.113.99").status_code == 429


def test_limit_behind_the_proxies_on_render(send, settings):
    settings.REST_FRAMEWORK = {**settings.REST_FRAMEWORK, "NUM_PROXIES": 3}

    def send_from(visitor, number):
        # A made-up address, the real one, then two proxies that change every time.
        chain = f"192.0.2.{number}, {visitor}, 172.68.0.{number}, 10.0.0.{number}"
        return send(x_forwarded_for=chain).status_code

    codes = [send_from("203.0.113.5", number) for number in range(6)]

    assert codes == [201] * 5 + [429]
    assert send_from("203.0.113.6", 7) == 201


def test_ip_address_is_never_stored(send):
    send()

    inquiry = Inquiry.objects.get()
    assert len(inquiry.ip_hash) == 64
    assert "127.0.0.1" not in str(vars(inquiry))


# Email failure


def test_email_failure_still_saves_the_enquiry(send, caplog):
    with (
        caplog.at_level(logging.ERROR),
        patch("django.core.mail.EmailMessage.send", side_effect=ConnectionRefusedError),
    ):
        response = send()

    assert (response.status_code, response.json()) == (201, SUCCESS)
    inquiry = Inquiry.objects.get()
    assert not inquiry.email_sent
    assert f"Could not send the email for enquiry {inquiry.pk}" in caplog.text
