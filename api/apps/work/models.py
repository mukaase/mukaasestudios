from django import forms
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from modelcluster.fields import ParentalManyToManyField
from wagtail.admin.panels import (
    FieldPanel,
    ObjectList,
    TabbedInterface,
    TitleFieldPanel,
)
from wagtail.fields import StreamField
from wagtail.models import Page

from .blocks import BodyBlock


class WorkIndexPage(Page):
    """Holds every case study. Drag the projects inside it to set their order."""

    max_count = 1
    parent_page_types = ["wagtailcore.Page"]
    subpage_types = ["work.ProjectPage"]
    admin_default_ordering = "ord"  # shows the drag handles by default
    preview_modes = []  # the frontend renders pages, not Django

    promote_panels = [FieldPanel("slug")]
    settings_panels = []

    class Meta:
        verbose_name = "work page"


class ProjectPage(Page):
    """One case study."""

    client_name = models.CharField(max_length=120)
    # Nullable so that an unfinished project can be saved as a draft. Publishing
    # still requires a value, as it does for the cover image.
    year = models.PositiveSmallIntegerField(
        null=True,
        validators=[MinValueValidator(1900), MaxValueValidator(2100)],
    )
    services = ParentalManyToManyField("services.Service", related_name="projects")
    summary = models.CharField(
        max_length=200,
        help_text="Shown on cards and in search results. Up to 200 characters.",
    )
    cover_image = models.ForeignKey(
        settings.WAGTAILIMAGES_IMAGE_MODEL,
        on_delete=models.PROTECT,
        null=True,
        related_name="+",
    )
    body = StreamField(BodyBlock(), blank=True)
    live_url = models.URLField(
        "live website", blank=True, help_text="For websites that people can visit."
    )
    featured = models.BooleanField(
        default=False, help_text="Tick to show this project on the home page."
    )

    parent_page_types = ["work.WorkIndexPage"]
    subpage_types = []
    preview_modes = []  # the frontend renders pages, not Django

    edit_handler = TabbedInterface(
        [
            ObjectList(
                [
                    TitleFieldPanel("title", placeholder="Project title*"),
                    FieldPanel("slug"),
                    FieldPanel("client_name"),
                    FieldPanel("year"),
                    FieldPanel(
                        "services",
                        widget=forms.CheckboxSelectMultiple,
                        required_on_save=False,
                    ),
                    FieldPanel("summary"),
                    FieldPanel("cover_image"),
                    FieldPanel("live_url"),
                    FieldPanel("featured"),
                ],
                heading="Details",
            ),
            ObjectList([FieldPanel("body")], heading="Body"),
            ObjectList(
                [
                    FieldPanel("seo_title", help_text="Leave empty to use the title."),
                    FieldPanel(
                        "search_description",
                        help_text="Leave empty to use the summary.",
                    ),
                ],
                heading="SEO",
            ),
        ]
    )

    class Meta:
        verbose_name = "project"
