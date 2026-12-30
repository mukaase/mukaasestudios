"""Settings shared by every environment. Values that vary come from env vars."""

import mimetypes
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # api/

env = environ.Env()

# Local development keeps its values in .env at the repo root. Real environment
# variables take precedence, and production has no .env file at all.
env_file = BASE_DIR.parent / ".env"
if env_file.is_file():
    env.read_env(env_file)

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = []

INSTALLED_APPS = [
    "apps.core",
    "apps.services",
    "apps.work",
    "apps.inquiries",
    "wagtail.contrib.settings",
    "wagtail.embeds",
    "wagtail.sites",
    "wagtail.users",
    "wagtail.snippets",
    "wagtail.documents",
    "wagtail.images",
    "wagtail.search",
    "wagtail.admin",
    "wagtail",
    "modelcluster",
    "taggit",
    "django_filters",
    "rest_framework",
    "corsheaders",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Database: PostgreSQL everywhere, tests included.
DATABASES = {"default": env.db("DATABASE_URL")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Authentication
AUTH_USER_MODEL = "core.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]

# Internationalisation
LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Accra"
USE_I18N = True
USE_TZ = True

# Static and media files
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
SERVE_MEDIA = False  # whether Django itself serves uploaded files
# Python 3.12 doesn't know this type, so files would be served as plain binary data.
mimetypes.add_type("image/webp", ".webp")

# Wagtail's page editor can exceed Django's default of 1,000 fields per form.
DATA_UPLOAD_MAX_NUMBER_FIELDS = 10_000

# Wagtail
WAGTAIL_SITE_NAME = "Mukaase Studios"
# Render provides the second one, which is right until there's a custom domain.
WAGTAILADMIN_BASE_URL = env("WAGTAILADMIN_BASE_URL", default="") or env(
    "RENDER_EXTERNAL_URL"
)
WAGTAILADMIN_USER_LOGIN_FORM = "apps.core.forms.LimitedLoginForm"
WAGTAILSEARCH_BACKENDS = {"default": {"BACKEND": "wagtail.search.backends.database"}}
WAGTAILIMAGES_IMAGE_MODEL = "core.StudioImage"
WAGTAILIMAGES_IMAGE_FORM_BASE = "apps.core.forms.StudioImageForm"
WAGTAILIMAGES_MAX_UPLOAD_SIZE = 20 * 1024 * 1024  # 20 MB
# Opening an image takes up to 10 MB of memory per megapixel. 25 fits in 512 MB.
WAGTAILIMAGES_MAX_IMAGE_PIXELS = env.int("MAX_IMAGE_MEGAPIXELS", default=25) * 10**6
WAGTAILDOCS_EXTENSIONS = ["csv", "docx", "pdf", "pptx", "txt", "xlsx", "zip"]

# Public API: JSON only, no user accounts for visitors.
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["apps.core.parsers.LimitedJSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    # Where the visitor's address is in X-Forwarded-For, counted from the end. The
    # limits need it to tell visitors apart, and to ignore a made-up address.
    "NUM_PROXIES": env.int("TRUSTED_PROXY_COUNT", default=0),
}

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_URLS_REGEX = r"^/api/.*$"

# Refreshing the website after content changes. Off while the URL is empty.
FRONTEND_REVALIDATE_URL = env("FRONTEND_REVALIDATE_URL", default="")
REVALIDATE_SECRET = env("REVALIDATE_SECRET", default="")

# Email. EMAIL_URL holds the whole account, e.g. smtp+tls://user:password@host:587
globals().update(env.email_url("EMAIL_URL"))
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")

# Enquiries
INQUIRY_NOTIFICATION_EMAILS = env.list("INQUIRY_NOTIFICATION_EMAILS")
IP_HASH_SALT = env("IP_HASH_SALT")
TURNSTILE_SECRET_KEY = env("TURNSTILE_SECRET_KEY", default="")
