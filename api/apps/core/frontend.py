"""Tell the website to rebuild pages after content changes."""

import json
import logging
from functools import partial
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)


def refresh_website(*tags: str) -> None:
    """Refresh everything the website fetched under these tags.

    The tags are "site", "services" and "projects". Does nothing until
    FRONTEND_REVALIDATE_URL is set.
    """
    if settings.FRONTEND_REVALIDATE_URL:
        # Wait for the commit, or the website could fetch the old content again.
        transaction.on_commit(partial(send_refresh, tags))


def send_refresh(tags) -> None:
    """Never raises: the content is saved, and the website still works."""
    request = Request(
        settings.FRONTEND_REVALIDATE_URL,
        data=json.dumps({"tags": tags}).encode(),
        headers={
            "Authorization": f"Bearer {settings.REVALIDATE_SECRET}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=5):
            pass
    except Exception:
        logger.exception("Could not refresh the website for: %s", ", ".join(tags))
