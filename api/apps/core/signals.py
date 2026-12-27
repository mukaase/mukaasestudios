from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .frontend import refresh_website
from .logins import forget_failed_logins, record_failed_login
from .models import SiteSettings, StudioImage


@receiver(post_save, sender=SiteSettings)
def site_settings_saved(**kwargs):
    refresh_website("site")


@receiver(post_save, sender=StudioImage)
def image_saved(created, **kwargs):
    if not created:  # nothing uses a new image yet
        refresh_website("projects")


@receiver(post_delete, sender=StudioImage)
def image_deleted(**kwargs):
    refresh_website("projects")


@receiver(user_login_failed)
def login_failed(request=None, **kwargs):
    if request is not None:
        record_failed_login(request)


@receiver(user_logged_in)
def logged_in(request, **kwargs):
    if request is not None:
        forget_failed_logins(request)
