import json
from unittest.mock import patch
from urllib.error import URLError

import pytest
from django.db import transaction
from wagtail.models import Site

from apps.core.frontend import refresh_website
from apps.core.models import SiteSettings

from .factories import ImageFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def urlopen():
    with patch("apps.core.frontend.urlopen") as urlopen:
        yield urlopen


def test_the_request(settings, urlopen, django_capture_on_commit_callbacks):
    settings.FRONTEND_REVALIDATE_URL = "https://www.example.com/api/revalidate"
    settings.REVALIDATE_SECRET = "shared-secret"

    with django_capture_on_commit_callbacks(execute=True):
        refresh_website("services", "projects")
        urlopen.assert_not_called()  # not before the change is saved

    request = urlopen.call_args.args[0]
    assert urlopen.call_args.kwargs == {"timeout": 5}
    assert request.full_url == "https://www.example.com/api/revalidate"
    assert request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer shared-secret"
    assert request.get_header("Content-type") == "application/json"
    assert json.loads(request.data) == {"tags": ["services", "projects"]}


def test_off_without_an_address(urlopen, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        refresh_website("site")

    assert callbacks == []
    urlopen.assert_not_called()


@pytest.mark.parametrize("problem", [URLError("down"), TimeoutError(), ValueError()])
def test_failure_is_logged_and_the_change_is_kept(
    problem, settings, urlopen, caplog, django_capture_on_commit_callbacks
):
    settings.FRONTEND_REVALIDATE_URL = "https://www.example.com/api/revalidate"
    urlopen.side_effect = problem

    with django_capture_on_commit_callbacks(execute=True):
        image = ImageFactory()
        image.title = "New title"
        image.save()

    image.refresh_from_db()
    assert image.title == "New title"
    assert "Could not refresh the website for: projects" in caplog.text


def test_nothing_is_sent_if_the_change_is_undone(
    settings, urlopen, django_capture_on_commit_callbacks
):
    settings.FRONTEND_REVALIDATE_URL = "https://www.example.com/api/revalidate"

    with django_capture_on_commit_callbacks(execute=True):
        with pytest.raises(RuntimeError), transaction.atomic():
            refresh_website("site")
            raise RuntimeError

    urlopen.assert_not_called()


def test_site_settings(refreshed):
    site_settings = SiteSettings.for_site(Site.objects.get(is_default_site=True))

    assert refreshed(site_settings.save) == {"site"}


def test_images(refreshed):
    assert refreshed(ImageFactory) == set()  # nothing uses it yet

    image = ImageFactory()
    assert refreshed(image.save) == {"projects"}
    assert refreshed(image.delete) == {"projects"}
