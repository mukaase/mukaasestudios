import json
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs

import pytest

from apps.inquiries.models import Inquiry

from .test_api import URL, VALID

pytestmark = pytest.mark.django_db


@pytest.fixture
def cloudflare(settings):
    settings.TURNSTILE_SECRET_KEY = "secret"
    with patch("apps.inquiries.turnstile.urlopen") as urlopen:
        yield urlopen


def answer(**result):
    return BytesIO(json.dumps(result).encode())


def http_error(status, body):
    return HTTPError("https://cloudflare", status, "Error", {}, BytesIO(body))


def send(client, **extra):
    return client.post(URL, {**VALID, **extra}, content_type="application/json")


def test_off_without_a_key(client):
    with patch("apps.inquiries.turnstile.urlopen") as urlopen:
        assert send(client).status_code == 201
    urlopen.assert_not_called()


def test_accepts_a_valid_token(client, cloudflare):
    cloudflare.return_value = answer(success=True)

    assert send(client, turnstile_token="token").status_code == 201

    sent = parse_qs(cloudflare.call_args.kwargs["data"].decode())
    assert sent == {"secret": ["secret"], "response": ["token"]}


def test_refuses_an_invalid_token(client, cloudflare):
    cloudflare.return_value = answer(
        success=False, **{"error-codes": ["invalid-input-response"]}
    )

    response = send(client, turnstile_token="token")

    assert response.status_code == 400
    assert response.json() == {
        "turnstile_token": ["Please complete the human check and try again."]
    }
    assert not Inquiry.objects.exists()


@pytest.mark.parametrize(
    "extra",
    [{}, {"turnstile_token": ["not", "text"]}, {"turnstile_token": "x" * 2049}],
)
def test_refuses_an_unusable_token(client, cloudflare, extra):
    assert send(client, **extra).status_code == 400
    cloudflare.assert_not_called()


def test_token_is_not_used_up_by_other_mistakes(client, cloudflare):
    send(client, turnstile_token="token", message="Short")

    cloudflare.assert_not_called()


def test_an_error_caused_by_the_token_is_refused(client, cloudflare):
    cloudflare.side_effect = http_error(400, b'{"error-codes": ["bad-request"]}')

    assert send(client, turnstile_token="token").status_code == 400


@pytest.mark.parametrize(
    "problem", [URLError("down"), TimeoutError(), http_error(503, b"<html>")]
)
def test_accepts_enquiries_when_cloudflare_is_down(client, cloudflare, problem):
    cloudflare.side_effect = problem

    assert send(client, turnstile_token="token").status_code == 201


def test_accepts_enquiries_when_our_key_is_wrong(client, cloudflare, caplog):
    # Cloudflare answers this one with an HTTP 400.
    cloudflare.side_effect = http_error(
        400, b'{"success": false, "error-codes": ["invalid-input-secret"]}'
    )

    assert send(client, turnstile_token="token").status_code == 201
    assert "invalid-input-secret" in caplog.text
