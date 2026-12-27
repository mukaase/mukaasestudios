# The production API. Build from this folder: docker build -t mukaase-api .
FROM python:3.12-slim

# The MALLOC settings make Python give memory back after opening a large image.
ENV PYTHONDONTWRITEBYTECODE=1 \
    MALLOC_ARENA_MAX=2 \
    MALLOC_MMAP_THRESHOLD_=131072 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod

WORKDIR /app

# Dependencies change less often than code, so they get their own cached layer.
COPY pyproject.toml constraints.txt ./
RUN pip install --no-cache-dir --root-user-action=ignore -c constraints.txt . && rm -rf build *.egg-info

COPY . .

# Settings need these to load. They exist for this one command only.
RUN DJANGO_HTTPS=off DJANGO_SECRET_KEY=build DJANGO_ALLOWED_HOSTS=build \
    WAGTAILADMIN_BASE_URL=http://build DATABASE_URL=postgres://build \
    EMAIL_URL=consolemail:// DEFAULT_FROM_EMAIL=build INQUIRY_NOTIFICATION_EMAILS=build \
    IP_HASH_SALT=build \
    python manage.py collectstatic --noinput

# The app can write to the media folder only, which is unused when there's a bucket.
RUN useradd --system --no-create-home app && install -d -o app media
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD ["python", "healthcheck.py"]

# Run "python manage.py migrate" as a separate step before starting a new version.
CMD ["gunicorn", "config.wsgi", "--config", "gunicorn.conf.py"]
