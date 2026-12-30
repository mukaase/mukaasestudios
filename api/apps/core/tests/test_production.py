"""Load the production settings the way a server does, in a process of their own."""

import importlib
import json
import os
import subprocess
import sys
from unittest.mock import patch

import pytest
from django.conf import settings as current

SECRET = "a-long-random-string-made-for-this-test-0123456789"
ENV = {
    "DJANGO_SETTINGS_MODULE": "config.settings.prod",
    "DJANGO_SECRET_KEY": SECRET,
    "DJANGO_ALLOWED_HOSTS": "api.example.com",
    "DJANGO_HTTPS": "on",
    "DJANGO_HSTS_SECONDS": "3600",
    "IP_HASH_SALT": SECRET,
    "DATABASE_URL": "postgres://user:password@db.example.com/name",
    "FRONTEND_REVALIDATE_URL": "",
    "REVALIDATE_SECRET": "",
    "MEDIA_BUCKET": "",
}
BUCKET = {
    "MEDIA_BUCKET": "mukaase",
    "MEDIA_ENDPOINT_URL": "https://account.example.com",
    "MEDIA_ACCESS_KEY_ID": "key",
    "MEDIA_SECRET_ACCESS_KEY": "secret",
    "MEDIA_DOMAIN": "media.example.com",
    "MEDIA_REGION": "auto",
}


def run(*args, **env):
    return subprocess.run(
        [sys.executable, *args],
        cwd=current.BASE_DIR,
        env={**os.environ, **ENV, **env},
        capture_output=True,
        text=True,
        timeout=60,
    )


def evaluate(expression, **env):
    """The value of an expression once Django has started with these settings."""
    result = run(
        "-c",
        "import django, json; django.setup();"
        "from django.conf import settings;"
        "from django.core.files.storage import default_storage;"
        f"print(json.dumps({expression}))",
        **env,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_djangos_production_check_is_clean():
    result = run("manage.py", "check", "--deploy", "--fail-level=WARNING", **BUCKET)

    assert result.returncode == 0, result.stderr
    assert "no issues" in result.stdout


@pytest.mark.parametrize(
    "env, problem",
    [
        ({"DJANGO_ALLOWED_HOSTS": ""}, "DJANGO_ALLOWED_HOSTS is empty"),
        ({"DJANGO_SECRET_KEY": "dev-only-change-me"}, "DJANGO_SECRET_KEY must be"),
        ({"DJANGO_SECRET_KEY": "short"}, "DJANGO_SECRET_KEY must be"),
        ({"IP_HASH_SALT": "dev-only-change-me"}, "IP_HASH_SALT must be"),
        (
            {"FRONTEND_REVALIDATE_URL": "https://example.com"},
            "REVALIDATE_SECRET must be",
        ),
        ({**BUCKET, "MEDIA_DOMAIN": ""}, "MEDIA_DOMAIN is needed too"),
    ],
)
def test_wont_start_with_unsafe_or_missing_settings(env, problem):
    result = run("-c", "import config.settings.prod", **env)

    assert result.returncode != 0
    assert problem in result.stderr


def test_render_provides_its_own_address():
    render = {
        "RENDER_EXTERNAL_HOSTNAME": "mukaase-api.onrender.com",
        "RENDER_EXTERNAL_URL": "https://mukaase-api.onrender.com",
        "WAGTAILADMIN_BASE_URL": "",
    }
    expression = "[settings.ALLOWED_HOSTS, settings.WAGTAILADMIN_BASE_URL]"

    assert evaluate(expression, **render, DJANGO_ALLOWED_HOSTS="") == [
        ["mukaase-api.onrender.com"],
        "https://mukaase-api.onrender.com",
    ]
    # Both work while a custom domain is being set up.
    assert evaluate(expression, **render)[0] == [
        "api.example.com",
        "mukaase-api.onrender.com",
    ]


@pytest.mark.parametrize("value, migrates", [("on", True), ("", False)])
def test_database_updates_at_startup_are_optional(monkeypatch, value, migrates):
    from config import wsgi

    monkeypatch.setenv("MIGRATE_ON_START", value)
    with patch("django.core.management.call_command") as call_command:
        importlib.reload(wsgi)

    assert call_command.called == migrates


def test_uploads_go_to_the_bucket():
    options = "default_storage.object_parameters, default_storage.file_overwrite"
    url, (parameters, overwrite), served_here = evaluate(
        f"[default_storage.url('images/mug one.webp'), [{options}],"
        " settings.SERVE_MEDIA]",
        **BUCKET,
    )

    assert url == "https://media.example.com/images/mug%20one.webp"
    assert parameters == {"CacheControl": "public, max-age=31536000, immutable"}
    assert overwrite is False
    assert served_here is False


def test_the_bucket_name_can_be_part_of_its_address():
    # Neon's buckets share one address, unlike Cloudflare's.
    neon = {
        **BUCKET,
        "MEDIA_ENDPOINT_URL": "https://neon.example.com",
        "MEDIA_DOMAIN": "neon.example.com/mukaase",
        "MEDIA_REGION": "eu-central-1",
    }
    public, upload = evaluate(
        "[default_storage.url('mug.webp'),"
        " default_storage.connection.meta.client.generate_presigned_url("
        "'put_object', Params={'Bucket': 'mukaase', 'Key': 'mug.webp'})]",
        **neon,
    )

    assert public == "https://neon.example.com/mukaase/mug.webp"
    assert upload.startswith(f"{public}?")
    assert "eu-central-1" in upload


def test_wagtail_can_pass_the_bucket_settings_on_to_delete_a_file():
    # It turns them into JSON, which this does too.
    path, args, options = evaluate("default_storage.deconstruct()", **BUCKET)

    assert path == "storages.backends.s3.S3Storage"
    assert options["bucket_name"] == "mukaase"


def test_warns_when_uploads_would_be_lost():
    result = run("-c", "import config.settings.prod")

    assert result.returncode == 0
    assert "uploaded images will be lost" in result.stderr


def test_https_can_be_off_on_your_own_computer():
    values = evaluate(
        "[settings.SECURE_SSL_REDIRECT, settings.SESSION_COOKIE_SECURE,"
        " settings.SECURE_HSTS_SECONDS, settings.SECURE_PROXY_SSL_HEADER,"
        " settings.SERVE_MEDIA]",
        DJANGO_HTTPS="off",
        DJANGO_SECRET_KEY="dev-only-change-me",
    )

    assert values == [False, False, 0, None, True]
