"""WSGI entry point, used by gunicorn in production."""

import os

from django.core.management import call_command
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

application = get_wsgi_application()

# Only for hosts that can't run this as a separate step, and with a single worker.
# If it fails, the new version doesn't start and the host keeps the old one.
if os.environ.get("MIGRATE_ON_START") == "on":
    call_command("migrate", interactive=False)
