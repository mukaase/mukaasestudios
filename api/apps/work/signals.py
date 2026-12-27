from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from wagtail.models import PageViewRestriction
from wagtail.signals import page_published, page_unpublished, post_page_move

from apps.core.frontend import refresh_website

from .models import ProjectPage


# Moving includes dragging a project to a new place in the list.
@receiver([page_published, page_unpublished, post_page_move], sender=ProjectPage)
@receiver(post_delete, sender=ProjectPage)
def project_changed(**kwargs):
    refresh_website("projects")


@receiver([post_save, post_delete], sender=PageViewRestriction)
def privacy_changed(**kwargs):
    # Private projects aren't in the API, so they must leave the website too.
    refresh_website("projects")
