import pytest
from django.core.exceptions import ValidationError
from wagtail.models import Site

from apps.core.models import SiteSettings

pytestmark = pytest.mark.django_db

URL = "/api/v1/site/"


@pytest.fixture
def site():
    return Site.objects.get(is_default_site=True)


def test_defaults(client):
    response = client.get(URL)

    assert response.status_code == 200
    assert response.json() == {
        "tagline": "Allow, let us cook.",
        "whatsapp_number": "",
        "email": "",
        "instagram_url": "",
        "tiktok_url": "",
        "x_url": "",
        "snapchat_url": "",
        "youtube_url": "",
        "pinterest_url": "",
        "behance_url": "",
        "linkedin_url": "",
    }


def test_saved_values(client, site):
    values = {
        "tagline": "Something new.",
        "whatsapp_number": "233241234567",
        "email": "hello@example.com",
        "instagram_url": "https://instagram.com/example",
        "tiktok_url": "https://tiktok.com/@example",
        "x_url": "https://x.com/example",
        "snapchat_url": "https://snapchat.com/add/example",
        "youtube_url": "https://youtube.com/@example",
        "pinterest_url": "https://pinterest.com/example",
        "behance_url": "https://behance.net/example",
        "linkedin_url": "https://linkedin.com/company/example",
    }
    SiteSettings.objects.create(site=site, **values)

    assert client.get(URL).json() == values


def test_read_only(client):
    response = client.post(URL, {"tagline": "Nope"}, content_type="application/json")

    assert response.status_code == 405


@pytest.mark.parametrize("number", ["", "233241234567", "14155550123"])
def test_valid_whatsapp_numbers(site, number):
    SiteSettings(site=site, whatsapp_number=number).full_clean()


@pytest.mark.parametrize(
    "number", ["+233241234567", "233 24 123 4567", "0241234567", "2332412", "call me"]
)
def test_invalid_whatsapp_numbers(site, number):
    with pytest.raises(ValidationError) as error:
        SiteSettings(site=site, whatsapp_number=number).full_clean()

    assert list(error.value.message_dict) == ["whatsapp_number"]


@pytest.mark.parametrize(
    ("field", "value"),
    [("tagline", ""), ("email", "not-an-email"), ("x_url", "not a link")],
)
def test_other_invalid_values(site, field, value):
    with pytest.raises(ValidationError) as error:
        SiteSettings(site=site, **{field: value}).full_clean()

    assert list(error.value.message_dict) == [field]


def test_admin_form_loads(admin_client, site):
    response = admin_client.get(f"/admin/settings/core/sitesettings/{site.pk}/")

    assert response.status_code == 200
    assert "Snapchat" in response.content.decode()
