"""Used by Docker to see whether the API and its database are working."""

import os
from urllib.request import Request, urlopen

port = os.environ.get("PORT", "8000")
# Django only answers to its own domain names.
host = os.environ["DJANGO_ALLOWED_HOSTS"].split(",")[0].strip().lstrip(".")
urlopen(Request(f"http://127.0.0.1:{port}/api/health/", headers={"Host": host}))
