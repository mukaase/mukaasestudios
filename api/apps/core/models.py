from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.images.models import AbstractImage, AbstractRendition, Image

from .images import one_at_a_time


class User(AbstractUser):
    """Admin user.

    Same as Django's default for now. It exists from the first migration because
    swapping the user model later (e.g. for the client portal) is very hard.
    """


class FailedLogin(models.Model):
    """A wrong password in the admin, kept only while it counts towards the limit."""

    ip_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["ip_hash", "created_at"])]

    def __str__(self):
        return f"Failed login at {self.created_at}"


class StudioImage(AbstractImage):
    """Image library entry. The description is required: it becomes the alt text."""

    description = models.CharField(
        max_length=255,
        help_text="Say what the image shows, for people who can't see it.",
    )

    admin_form_fields = Image.admin_form_fields

    class Meta(AbstractImage.Meta):
        verbose_name = "image"
        verbose_name_plural = "images"
        permissions = [("choose_image", "Can choose image")]

    def generate_rendition_file(self, *args, **kwargs):
        with one_at_a_time:
            return super().generate_rendition_file(*args, **kwargs)


class StudioRendition(AbstractRendition):
    """A resized copy of a StudioImage, created and cached by Wagtail."""

    image = models.ForeignKey(
        StudioImage, on_delete=models.CASCADE, related_name="renditions"
    )

    class Meta:
        unique_together = [("image", "filter_spec", "focal_point_key")]


validate_whatsapp_number = RegexValidator(
    r"^[1-9][0-9]{7,14}\Z",
    "Use digits only, starting with the country code, e.g. 233241234567.",
)


@register_setting(icon="cog")
class SiteSettings(BaseSiteSetting):
    """Tagline, contact details and social links shown across the website."""

    tagline = models.CharField(max_length=120, default="Allow, let us cook.")
    whatsapp_number = models.CharField(
        "WhatsApp number",
        max_length=20,
        blank=True,
        validators=[validate_whatsapp_number],
        help_text="Country code first, digits only, e.g. 233241234567.",
    )
    email = models.EmailField(blank=True)
    instagram_url = models.URLField("Instagram", blank=True)
    tiktok_url = models.URLField("TikTok", blank=True)
    x_url = models.URLField("X", blank=True)
    snapchat_url = models.URLField("Snapchat", blank=True)
    youtube_url = models.URLField("YouTube", blank=True)
    pinterest_url = models.URLField("Pinterest", blank=True)
    behance_url = models.URLField("Behance", blank=True)
    linkedin_url = models.URLField("LinkedIn", blank=True)

    panels = [
        FieldPanel("tagline"),
        MultiFieldPanel(
            [FieldPanel("whatsapp_number"), FieldPanel("email")],
            heading="Contact",
        ),
        MultiFieldPanel(
            [
                FieldPanel("instagram_url"),
                FieldPanel("tiktok_url"),
                FieldPanel("x_url"),
                FieldPanel("snapchat_url"),
                FieldPanel("youtube_url"),
                FieldPanel("pinterest_url"),
                FieldPanel("behance_url"),
                FieldPanel("linkedin_url"),
            ],
            heading="Social links",
        ),
    ]

    class Meta:
        verbose_name = "site settings"
        verbose_name_plural = "site settings"
