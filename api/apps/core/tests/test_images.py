import mimetypes
from io import BytesIO
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image, ImageFile
from wagtail.images.rect import Rect
from wagtail.images.tests.utils import get_test_image_file
from willow.plugins.pillow import PillowImage

from apps.core.models import StudioImage
from apps.core.serializers import serialize_image

from .factories import ImageFactory

pytestmark = pytest.mark.django_db


def upload(admin_client, **data):
    file = SimpleUploadedFile("mug.png", get_test_image_file().file.getvalue())
    return admin_client.post(
        reverse("wagtailimages:add"),
        {"title": "Mug", "file": file, "collection": 1, **data},
    )


def test_upload_needs_a_description(admin_client):
    response = upload(admin_client, description="")

    assert response.status_code == 200
    assert list(response.context["form"].errors) == ["description"]
    assert not StudioImage.objects.exists()


def test_upload_with_a_description(admin_client):
    response = upload(admin_client, description="Orange mug with the studio logo")

    assert response.status_code == 302
    assert StudioImage.objects.get().description == "Orange mug with the studio logo"


def test_adding_several_images_asks_for_descriptions_afterwards(admin_client):
    file = SimpleUploadedFile("mug.jpg", jpeg((300, 200)))
    response = admin_client.post(
        reverse("wagtailimages:add_multiple"), {"title": "Mug", "files[]": file}
    )
    upload_id = response.json()["uploaded_file_id"]
    assert not StudioImage.objects.exists()

    prefix = f"uploaded-image-{upload_id}"
    response = admin_client.post(
        reverse("wagtailimages:create_multiple_from_uploaded_image", args=[upload_id]),
        {
            f"{prefix}-title": "Mug",
            f"{prefix}-description": "Orange mug",
            f"{prefix}-collection": 1,
        },
    )

    assert response.json()["success"]
    assert StudioImage.objects.get().description == "Orange mug"


def test_upload_limit_is_20_mb(settings):
    assert settings.WAGTAILIMAGES_MAX_UPLOAD_SIZE == 20 * 1024 * 1024


def jpeg(size):
    file = BytesIO()
    Image.new("RGB", size, "orange").save(file, "JPEG", progressive=True)
    return file.getvalue()


def test_too_many_pixels_are_refused_before_opening_the_image(admin_client):
    file = SimpleUploadedFile("mug.jpg", jpeg((5001, 5000)))

    with patch.object(ImageFile.ImageFile, "load") as load:
        response = upload(admin_client, description="Mug", file=file)

    load.assert_not_called()
    assert response.context["form"].errors["file"] == [
        "This image is too large for the server to resize. Export a smaller copy, "
        "up to 25 megapixels, such as 5000 × 5000 pixels."
    ]


def test_upload_opens_the_image_once(admin_client):
    file = SimpleUploadedFile("mug.jpg", jpeg((300, 200)))

    with patch.object(
        ImageFile.ImageFile, "load", autospec=True, side_effect=ImageFile.ImageFile.load
    ) as load:
        response = upload(admin_client, description="Mug", file=file)

    assert response.status_code == 302
    assert load.call_count == 1
    image = StudioImage.objects.get()
    assert (image.width, image.height) == (300, 200)


def test_cropping_to_the_full_size_makes_no_copy():
    image = PillowImage(Image.new("RGB", (30, 20)))

    assert image.crop(Rect(0, 0, 30, 20)).image is image.image
    assert image.crop(Rect(5, 0, 30, 20)).image.size == (25, 20)


def test_damaged_images_are_refused(admin_client):
    file = SimpleUploadedFile("mug.jpg", jpeg((300, 200))[:-400])

    response = upload(admin_client, description="Mug", file=file)

    assert response.context["form"].errors["file"] == [
        "This image seems to be damaged. Please export it again."
    ]


def test_editing_the_details_keeps_the_file(admin_client):
    image = ImageFactory()
    url = reverse("wagtailimages:edit", args=[image.pk])

    response = admin_client.post(
        url, {"title": "New", "description": "New", "collection": 1}
    )

    assert response.status_code == 302
    assert StudioImage.objects.get().title == "New"


def test_webp_files_have_an_image_content_type():
    assert mimetypes.guess_type("mug.webp")[0] == "image/webp"


def test_large_image_gets_two_sizes(rf):
    image = ImageFactory(size=(2000, 1000), description="Orange mug")

    data = serialize_image(image, rf.get("/"))

    assert data["alt"] == "Orange mug"
    assert [(s["width"], s["height"]) for s in data["sources"]] == [
        (800, 400),
        (1600, 800),
    ]
    for source in data["sources"]:
        assert source["url"].startswith("http://testserver/media/images/")
        assert source["url"].endswith(".webp")


@pytest.mark.parametrize(
    ("width", "expected"), [(1000, [800, 1000]), (800, [800]), (300, [300])]
)
def test_small_images_are_not_enlarged_or_repeated(rf, width, expected):
    image = ImageFactory(size=(width, 200))

    data = serialize_image(image, rf.get("/"))

    assert [source["width"] for source in data["sources"]] == expected
