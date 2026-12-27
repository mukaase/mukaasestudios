"""Optional Cloudflare Turnstile check, on when TURNSTILE_SECRET_KEY is set."""

import json
import logging
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings

logger = logging.getLogger(__name__)

VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

MAX_TOKEN_LENGTH = 2048  # set by Cloudflare

# Problems with our key or with Cloudflare, not with the visitor.
OUR_FAULT = {"missing-input-secret", "invalid-input-secret", "internal-error"}


def ask_cloudflare(data: bytes) -> dict:
    try:
        with urlopen(VERIFY_URL, data=data, timeout=5) as response:
            return json.load(response)
    except HTTPError as error:
        # Some refusals come as an HTTP error, with the reason in the body.
        return json.load(error)


def passes_turnstile(token) -> bool:
    """Whether to accept the visitor.

    If the check itself is broken, let them through: losing a client is worse than
    receiving some spam.
    """
    if not settings.TURNSTILE_SECRET_KEY:
        return True
    if not isinstance(token, str) or not 0 < len(token) <= MAX_TOKEN_LENGTH:
        return False

    data = urlencode({"secret": settings.TURNSTILE_SECRET_KEY, "response": token})
    try:
        result = ask_cloudflare(data.encode())
    except (OSError, ValueError):
        logger.exception("Could not reach Turnstile, so the check was skipped")
        return True

    errors = set(result.get("error-codes") or [])
    if errors & OUR_FAULT:
        logger.error("Turnstile check skipped because of an error: %s", errors)
        return True
    return result.get("success") is True
