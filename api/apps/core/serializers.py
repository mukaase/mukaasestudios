import re

from rest_framework import serializers
from wagtail.rich_text import expand_db_html

from .models import SiteSettings

# Every image in the API comes in these sizes. Smaller originals aren't enlarged.
IMAGE_SPECS = ("width-800|format-webp", "width-1600|format-webp")


def serialize_image(image, request):
    """Alt text plus one entry per size, smallest first."""
    renditions = image.get_renditions(*IMAGE_SPECS).values()
    # An original narrower than 1600px gives the same width twice; keep one.
    by_width = {rendition.width: rendition for rendition in renditions}
    return {
        "alt": image.description,
        "sources": [
            {
                "url": request.build_absolute_uri(rendition.url),
                "width": width,
                "height": rendition.height,
            }
            for width, rendition in sorted(by_width.items())
        ],
    }


def serialize_rich_text(source):
    """Plain HTML with real links, without the editor's internal block keys."""
    html = expand_db_html(source)
    return re.sub(r'(<[^>]*?) data-block-key="[^"]*"', r"\1", html)


class RichTextHTMLField(serializers.CharField):
    def to_representation(self, value):
        return serialize_rich_text(super().to_representation(value))


class SiteSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteSettings
        fields = [
            "tagline",
            "whatsapp_number",
            "email",
            "instagram_url",
            "tiktok_url",
            "x_url",
            "snapchat_url",
            "youtube_url",
            "pinterest_url",
            "behance_url",
            "linkedin_url",
        ]
