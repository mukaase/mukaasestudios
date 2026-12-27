from decimal import Decimal

import pytest

from .factories import ServiceFactory

pytestmark = pytest.mark.django_db

URL = "/api/v1/services/"


def test_response_shape(client):
    ServiceFactory(
        name="Brand identity",
        slug="brand-identity",
        short_description="Look like yourself everywhere.",
        description='<p data-block-key="a1b2c">A <b>full</b> identity.</p>',
        deliverables=[("item", "Logo"), ("item", "Brand guidelines")],
        starting_price_ghs=Decimal("1500"),
    )

    response = client.get(URL)

    assert response.status_code == 200
    assert response.json() == [
        {
            "name": "Brand identity",
            "slug": "brand-identity",
            "short_description": "Look like yourself everywhere.",
            "description": "<p>A <b>full</b> identity.</p>",
            "deliverables": ["Logo", "Brand guidelines"],
            "starting_price_ghs": "1500.00",
        }
    ]


def test_optional_fields_when_empty(client):
    ServiceFactory()

    [service] = client.get(URL).json()

    assert service["description"] == ""
    assert service["deliverables"] == []
    assert service["starting_price_ghs"] is None


def test_services_follow_admin_order(client):
    ServiceFactory(slug="third", sort_order=3)
    ServiceFactory(slug="first", sort_order=1)
    ServiceFactory(slug="second", sort_order=2)

    slugs = [service["slug"] for service in client.get(URL).json()]

    assert slugs == ["first", "second", "third"]


def test_inactive_services_are_hidden(client):
    ServiceFactory(slug="shown")
    ServiceFactory(slug="hidden", is_active=False)

    slugs = [service["slug"] for service in client.get(URL).json()]

    assert slugs == ["shown"]


def test_no_services_returns_empty_list(client):
    assert client.get(URL).json() == []


def test_read_only(client):
    response = client.post(URL, {"name": "Nope"}, content_type="application/json")

    assert response.status_code == 405
