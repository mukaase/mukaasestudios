"""Building blocks for the body of a case study.

Their JSON form is defined in serializers.py. Add new blocks in both places.
"""

from wagtail import blocks
from wagtail.images.blocks import ImageChooserBlock

from .video import validate_video_url


class ImageBlock(blocks.StructBlock):
    image = ImageChooserBlock()
    caption = blocks.CharBlock(required=False, max_length=200)

    class Meta:
        icon = "image"


class VideoBlock(blocks.StructBlock):
    url = blocks.URLBlock(
        label="Link",
        validators=[validate_video_url],
        help_text="A YouTube, Vimeo or Mux link.",
    )
    title = blocks.CharBlock(
        max_length=120, help_text="Say what the video is, for screen readers."
    )

    class Meta:
        icon = "media"
        label = "Video"


class QuoteBlock(blocks.StructBlock):
    text = blocks.TextBlock(rows=3)
    attribution = blocks.CharBlock(required=False, max_length=120)

    class Meta:
        icon = "openquote"


class StatBlock(blocks.StructBlock):
    label = blocks.CharBlock(max_length=80, help_text="e.g. Increase in orders")
    value = blocks.CharBlock(max_length=20, help_text="e.g. 40%")

    class Meta:
        icon = "order-up"


class BodyBlock(blocks.StreamBlock):
    heading = blocks.CharBlock(icon="title", max_length=120)
    rich_text = blocks.RichTextBlock(
        label="Text", features=["bold", "italic", "link", "ol", "ul"]
    )
    image = ImageBlock()
    gallery = blocks.ListBlock(ImageChooserBlock(label="Image"), icon="grip")
    video_embed = VideoBlock()
    quote = QuoteBlock()
    stat = StatBlock()
