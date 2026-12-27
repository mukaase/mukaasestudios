import pytest

from apps.inquiries.models import Inquiry

pytestmark = pytest.mark.django_db


def send(client, bytes_of_padding):
    data = {
        "name": "Ama",
        "email": "ama@example.com",
        "message": "We need a brand for our new shop.",
        "padding": "x" * bytes_of_padding,
    }
    return client.post("/api/v1/inquiries/", data, content_type="application/json")


def test_large_requests_are_refused(client):
    response = send(client, 100 * 1024)

    assert response.status_code == 413
    assert response.json() == {"detail": "This request is too large."}
    assert not Inquiry.objects.exists()


def test_the_longest_possible_enquiry_fits(client):
    assert send(client, 90 * 1024).status_code == 201
