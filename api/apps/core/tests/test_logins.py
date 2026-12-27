from datetime import timedelta

import pytest
from django.utils import timezone

from apps.core.logins import MAX_FAILURES
from apps.core.models import FailedLogin

pytestmark = pytest.mark.django_db

LOCKED_OUT = "Too many wrong passwords. Please try again in 15 minutes."


@pytest.fixture
def log_in(client, django_user_model):
    django_user_model.objects.create_superuser("kofi", password="right")

    def log_in(password, **headers):
        return client.post(
            "/admin/login/", {"username": "kofi", "password": password}, **headers
        )

    return log_in


def fail(log_in, times):
    for _ in range(times):
        response = log_in("wrong")
    return response


def test_locks_after_too_many_wrong_passwords(log_in):
    response = fail(log_in, MAX_FAILURES)
    assert LOCKED_OUT not in response.content.decode()

    # Not even the right password works now, or guessing could go on.
    response = log_in("right")
    assert response.status_code == 200
    assert LOCKED_OUT in response.content.decode()
    assert "_auth_user_id" not in response.wsgi_request.session


def test_attempts_while_locked_dont_extend_the_wait(log_in):
    fail(log_in, MAX_FAILURES + 3)

    assert FailedLogin.objects.count() == MAX_FAILURES


def test_opens_again_after_the_wait(log_in):
    fail(log_in, MAX_FAILURES)
    FailedLogin.objects.update(created_at=timezone.now() - timedelta(minutes=16))

    assert log_in("right").status_code == 302


def test_logging_in_starts_the_count_again(log_in):
    fail(log_in, MAX_FAILURES - 1)

    assert log_in("right").status_code == 302
    assert not FailedLogin.objects.exists()


def test_other_visitors_are_not_locked_out(log_in):
    fail(log_in, MAX_FAILURES)

    assert log_in("right", REMOTE_ADDR="10.0.0.9").status_code == 302


def test_a_made_up_address_doesnt_get_around_it(log_in):
    fail(log_in, MAX_FAILURES)

    response = log_in("right", HTTP_X_FORWARDED_FOR="10.0.0.9")

    assert LOCKED_OUT in response.content.decode()


def test_old_failures_are_deleted_and_no_address_is_kept(log_in):
    log_in("wrong")
    FailedLogin.objects.update(created_at=timezone.now() - timedelta(minutes=16))

    log_in("wrong")

    failure = FailedLogin.objects.get()
    assert len(failure.ip_hash) == 64
    assert "127.0.0.1" not in failure.ip_hash
