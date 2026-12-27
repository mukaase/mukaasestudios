from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.core.frontend import refresh_website

from .models import Service


@receiver([post_save, post_delete], sender=Service)
def service_changed(**kwargs):
    # Projects show the names of their services.
    refresh_website("services", "projects")
