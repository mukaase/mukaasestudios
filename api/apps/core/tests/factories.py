import factory
from factory.django import DjangoModelFactory
from wagtail.images.tests.utils import get_test_image_file

from apps.core.models import StudioImage


class ImageFactory(DjangoModelFactory):
    class Meta:
        model = StudioImage

    class Params:
        size = (20, 10)  # small, so that tests stay fast

    title = factory.Sequence(lambda n: f"Image {n}")
    description = "What the image shows"
    file = factory.LazyAttribute(lambda o: get_test_image_file(size=o.size))
