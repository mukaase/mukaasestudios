"""Keep large images from using up the server's memory.

A JPEG takes little space as a file, but opening one can take 10 MB of memory per
megapixel. Without this, Wagtail opens each upload four times, the first time before
it checks the number of pixels.
"""

from threading import Lock

from PIL import Image
from willow.image import (
    AvifImageFile,
    GIFImageFile,
    HeicImageFile,
    JPEGImageFile,
    PNGImageFile,
    WebPImageFile,
)
from willow.plugins.pillow import PillowImage
from willow.registry import registry

# Hold this while opening an image, so that several never add up.
one_at_a_time = Lock()


def get_size(image_file):
    """The size is at the start of the file, so there's no need to open all of it."""
    image_file.f.seek(0)
    return Image.open(image_file.f).size


def get_frame_count(image_file):
    return 1  # the same answer as Willow gives when it uses Pillow


for image_class in [
    AvifImageFile,
    GIFImageFile,
    HeicImageFile,
    JPEGImageFile,
    PNGImageFile,
    WebPImageFile,
]:
    registry.register_operation(image_class, "get_size", get_size)
    registry.register_operation(image_class, "get_frame_count", get_frame_count)


willow_crop = PillowImage.crop


def crop(image, rect):
    """Wagtail crops every image, even to its full size, which copies all of it."""
    if tuple(rect) == (0, 0, *image.image.size):
        return image
    return willow_crop(image, rect)


PillowImage.crop = crop


def is_damaged(file) -> bool:
    """Open the whole image once, to catch files that were cut short."""
    with one_at_a_time:
        try:
            file.seek(0)
            Image.open(file).load()
        except Exception:  # Pillow raises many kinds
            return True
        finally:
            file.seek(0)
    return False
