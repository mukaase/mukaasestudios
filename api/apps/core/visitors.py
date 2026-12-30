import hashlib
import hmac

from django.conf import settings
from rest_framework.throttling import BaseThrottle


def get_ip_hash(request) -> str:
    """Recognise a visitor again without keeping their IP address."""
    # DRF finds the real address in X-Forwarded-For, using TRUSTED_PROXY_COUNT.
    # There is none when code, rather than a visitor, makes the request.
    ip = BaseThrottle().get_ident(request) or ""
    return hmac.new(
        settings.IP_HASH_SALT.encode(), ip.encode(), hashlib.sha256
    ).hexdigest()
