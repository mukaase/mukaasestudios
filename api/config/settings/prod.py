"""Production. Everything specific to the host comes from environment variables."""

import os
import warnings

from django.core.exceptions import ImproperlyConfigured

from .base import *

DEBUG = False
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])
# Render's own address for the server. Its health checks use it too.
if render_host := env("RENDER_EXTERNAL_HOSTNAME", default=""):
    ALLOWED_HOSTS.append(render_host)
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS is empty: add the API's domain.")

# Turn off only to run the production image on your own computer.
HTTPS = env.bool("DJANGO_HTTPS", default=True)

if HTTPS:
    # .env.example is public, so its values would let anyone forge a login.
    for name in ["DJANGO_SECRET_KEY", "IP_HASH_SALT"]:
        if len(env(name)) < 32 or env(name).startswith("dev-only"):
            raise ImproperlyConfigured(f"{name} must be a long random string.")
    if FRONTEND_REVALIDATE_URL and len(REVALIDATE_SECRET) < 32:
        raise ImproperlyConfigured("REVALIDATE_SECRET must be a long random string.")

# The host's proxy handles HTTPS and says so in this header.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if HTTPS else None
SECURE_SSL_REDIRECT = HTTPS
SECURE_REDIRECT_EXEMPT = [r"^api/(health|live)/$"]  # hosts check it over plain HTTP
SESSION_COOKIE_SECURE = HTTPS
CSRF_COOKIE_SECURE = HTTPS
# Browsers remember this, so it's hard to undo. Raise it to 31536000 (a year) once
# the live site has worked over HTTPS for a while.
SECURE_HSTS_SECONDS = env.int("DJANGO_HSTS_SECONDS", default=3600) if HTTPS else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = HTTPS
# W021 suggests the browsers' HSTS preload list, which is for whole domains only.
SILENCED_SYSTEM_CHECKS = ["security.W021"]

# whitenoise serves the admin's CSS and JavaScript, compressed and cached for good.
MIDDLEWARE = [
    MIDDLEWARE[0],  # SecurityMiddleware must stay first
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:],
]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# Uploaded files go to an S3-compatible bucket, such as Neon or Cloudflare R2.
if bucket := env("MEDIA_BUCKET", default=""):
    for name in [
        "MEDIA_ENDPOINT_URL",
        "MEDIA_ACCESS_KEY_ID",
        "MEDIA_SECRET_ACCESS_KEY",
        "MEDIA_DOMAIN",
    ]:
        if not env(name, default=""):
            raise ImproperlyConfigured(f"MEDIA_BUCKET is set, so {name} is needed too.")
    # boto3's newer checksums aren't accepted by every S3-compatible service.
    os.environ.setdefault("AWS_REQUEST_CHECKSUM_CALCULATION", "when_required")
    os.environ.setdefault("AWS_RESPONSE_CHECKSUM_VALIDATION", "when_required")
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": bucket,
            "endpoint_url": env("MEDIA_ENDPOINT_URL"),
            "access_key": env("MEDIA_ACCESS_KEY_ID"),
            "secret_key": env("MEDIA_SECRET_ACCESS_KEY"),
            "region_name": env("MEDIA_REGION", default="auto"),
            # Files are public, so links are plain and can be cached.
            "custom_domain": env("MEDIA_DOMAIN"),
            "querystring_auth": False,
            "file_overwrite": False,
            "object_parameters": {
                "CacheControl": "public, max-age=31536000, immutable"
            },
            # Plain values only: Wagtail passes these on when it deletes a file.
            "signature_version": "s3v4",
            "addressing_style": "path",
        },
    }
elif HTTPS:
    warnings.warn(
        "MEDIA_BUCKET is not set: uploaded images will be lost on the next deploy.",
        stacklevel=1,
    )
else:
    SERVE_MEDIA = True

# Everything goes to the host's log viewer.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "{levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "plain"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    # Wagtail's background tasks report every step they take.
    "loggers": {"django_tasks": {"level": "WARNING"}},
}
