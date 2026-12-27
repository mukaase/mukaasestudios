"""How gunicorn runs the API in production."""

import os

# Hosts such as Render and Railway choose the port.
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"

# Each worker is a separate copy of the app and takes the most memory. Threads share
# one worker, so a slow upload or email doesn't hold up everyone else.
workers = int(os.environ.get("WEB_WORKERS") or 1)
worker_class = "gthread"
threads = 4

# A free server is slow: starting with a new, empty database takes it two minutes.
timeout = 300

# Replace workers now and then, so memory used by big images is given back.
max_requests = 500
max_requests_jitter = 50

# Docker's /tmp can be on a slow disk, which makes gunicorn think a worker is stuck.
worker_tmp_dir = "/dev/shm"

# For gunicorn's own command-line tool, which isn't used here.
control_socket_disable = True
