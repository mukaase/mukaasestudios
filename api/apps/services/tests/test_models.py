import pytest
from django.core.exceptions import ValidationError

from .factories import ServiceFactory

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("slug", "not a slug"),
        ("short_description", ""),
        ("short_description", "x" * 161),
        ("starting_price_ghs", "-1"),
    ],
)
def test_invalid_values_are_rejected(field, value):
    service = ServiceFactory.build(**{field: value})

    with pytest.raises(ValidationError) as error:
        service.full_clean()

    assert list(error.value.message_dict) == [field]


def test_valid_limits_are_accepted():
    ServiceFactory.build(
        short_description="x" * 160, starting_price_ghs="0"
    ).full_clean()


def test_slug_must_be_unique():
    ServiceFactory(slug="web-development")

    with pytest.raises(ValidationError, match="Slug already exists"):
        ServiceFactory.build(slug="web-development").full_clean()
