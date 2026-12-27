from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def test_settings(settings, tmp_path):
    # Keep files uploaded by tests out of the real media folder.
    settings.MEDIA_ROOT = tmp_path
    # Never depend on, or call out with, what a developer has in .env.
    settings.INQUIRY_NOTIFICATION_EMAILS = ["studio@example.com"]
    settings.TURNSTILE_SECRET_KEY = ""
    settings.FRONTEND_REVALIDATE_URL = ""
    settings.WAGTAILADMIN_BASE_URL = "https://api.example.com"
    # The real hasher is slow on purpose, which adds up when tests log in.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def refreshed(settings, django_capture_on_commit_callbacks):
    """Call it with an action to get the tags that the website was sent."""
    settings.FRONTEND_REVALIDATE_URL = "https://www.example.com/api/revalidate"
    settings.REVALIDATE_SECRET = "shared-secret"

    def refreshed(action):
        with (
            patch("apps.core.frontend.send_refresh") as send,
            django_capture_on_commit_callbacks(execute=True),
        ):
            action()
        return {tag for call in send.call_args_list for tag in call.args[0]}

    return refreshed
