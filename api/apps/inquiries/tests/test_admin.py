from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.inquiries.models import Inquiry
from apps.services.models import Service
from apps.services.tests.factories import ServiceFactory

from .factories import InquiryFactory

pytestmark = pytest.mark.django_db

LIST = "/admin/inquiries/"


def get_names(admin_client, **params):
    response = admin_client.get(LIST, params)
    assert response.status_code == 200
    return [inquiry.name for inquiry in response.context["object_list"]]


def test_column_headings(admin_client):
    InquiryFactory()

    table = admin_client.get(LIST).context["table"]

    assert [str(column.label) for column in table.columns.values()] == [
        "Name",
        "Service",
        "Budget",
        "Status",
        "Received",
        "Email sent",
    ]


def test_newest_first(admin_client):
    older = InquiryFactory(name="Older")
    InquiryFactory(name="Newer")
    Inquiry.objects.filter(pk=older.pk).update(
        created_at=timezone.now() - timedelta(days=1)
    )

    assert get_names(admin_client) == ["Newer", "Older"]


def test_filters_and_search(admin_client):
    service = ServiceFactory()
    old = InquiryFactory(name="Old", status="won", service=service, company="Kente Co")
    InquiryFactory(name="Recent")
    Inquiry.objects.filter(pk=old.pk).update(
        created_at=timezone.now() - timedelta(days=30)
    )
    yesterday = (timezone.now() - timedelta(days=1)).date()

    assert get_names(admin_client, status="won") == ["Old"]
    assert get_names(admin_client, service=service.pk) == ["Old"]
    assert get_names(admin_client, created_at_from=yesterday) == ["Recent"]
    assert get_names(admin_client, created_at_to=yesterday) == ["Old"]
    assert get_names(admin_client, q="kente") == ["Old"]


def test_only_status_and_notes_can_be_changed(admin_client):
    inquiry = InquiryFactory()
    url = reverse("inquiries:edit", args=[inquiry.pk])
    assert inquiry.message.split()[-1] in admin_client.get(url).content.decode()

    response = admin_client.post(
        url,
        {"status": "quoted", "internal_notes": "Sent a quote", "name": "Changed"},
    )

    assert response.status_code == 302
    inquiry.refresh_from_db()
    assert (inquiry.status, inquiry.internal_notes) == ("quoted", "Sent a quote")
    assert inquiry.name == "Ama Mensah"


def test_details_are_readable_and_safe(admin_client):
    inquiry = InquiryFactory(message="First line of it all.\n<b>Second</b> line.")

    response = admin_client.get(reverse("inquiries:edit", args=[inquiry.pk]))

    content = response.content.decode()
    assert "First line of it all.<br>&lt;b&gt;Second&lt;/b&gt; line." in content
    assert "Not sure yet" in content  # service
    assert "Not given" in content  # WhatsApp, company and source


def test_cannot_add_by_hand(admin_client):
    assert reverse("inquiries:add") not in admin_client.get(LIST).content.decode()

    admin_client.post(reverse("inquiries:add"), {"status": "new"})

    assert not Inquiry.objects.exists()


def test_can_delete_spam(admin_client):
    inquiry = InquiryFactory()

    admin_client.post(reverse("inquiries:delete", args=[inquiry.pk]))

    assert not Inquiry.objects.exists()


def test_service_with_enquiries_cannot_be_deleted(admin_client):
    service = InquiryFactory(service=ServiceFactory()).service
    unused = ServiceFactory()

    for item in [service, unused]:
        url = reverse(Service.snippet_viewset.get_url_name("delete"), args=[item.pk])
        assert admin_client.get(url).status_code == 200
        admin_client.post(url)

    assert list(Service.objects.all()) == [service]
