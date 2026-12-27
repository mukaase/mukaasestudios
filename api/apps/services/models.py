from django.core.validators import MinValueValidator
from django.db import models
from wagtail.admin.panels import FieldPanel, TitleFieldPanel
from wagtail.blocks import CharBlock
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Orderable


class Service(Orderable):
    """Something the studio offers. Drag to reorder in the admin."""

    name = models.CharField(max_length=80)
    slug = models.SlugField(
        max_length=80,
        unique=True,
        help_text="Used in web addresses, e.g. brand-identity.",
    )
    short_description = models.CharField(
        max_length=160, help_text="Shown on cards. Up to 160 characters."
    )
    description = RichTextField(blank=True, features=["bold", "italic", "ol", "ul"])
    deliverables = StreamField(
        [("item", CharBlock(max_length=120, label="Deliverable"))],
        blank=True,
        help_text="What the client receives, one short line each.",
    )
    starting_price_ghs = models.DecimalField(
        "starting price (GHS)",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text='Shown as "from GHS …". Leave empty to hide the price.',
    )
    is_active = models.BooleanField(
        "active", default=True, help_text="Untick to hide this service."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    panels = [
        TitleFieldPanel("name", placeholder="Name*"),
        FieldPanel("slug"),
        FieldPanel("short_description"),
        FieldPanel("description"),
        FieldPanel("deliverables"),
        FieldPanel("starting_price_ghs"),
        FieldPanel("is_active"),
    ]

    class Meta(Orderable.Meta):
        verbose_name = "service"
        verbose_name_plural = "services"

    def __str__(self):
        return self.name
