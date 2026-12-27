import pytest

from apps.inquiries.phone import normalise_whatsapp_number


@pytest.mark.parametrize(
    "text",
    [
        "0241234567",
        "024 123 4567",
        "024-123-4567",
        "241234567",
        "+233 24 123 4567",
        "233241234567",
        "00233241234567",
        "+233 (0)24 123 4567",
        "+2330241234567",
    ],
)
def test_ghanaian_numbers(text):
    assert normalise_whatsapp_number(text) == "233241234567"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("+44 7700 900123", "447700900123"),
        ("1 (415) 555-0123", "14155550123"),
        ("+2348031234567", "2348031234567"),
    ],
)
def test_other_countries_with_country_code(text, expected):
    assert normalise_whatsapp_number(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "08031234567",  # Nigerian, without its country code
        "024 123 456",
        "+233 24 1234",
        "+233 24 123 45678",
        "1234567",
        "call me",
        "@ama",
        "",
    ],
)
def test_not_a_usable_number(text):
    assert normalise_whatsapp_number(text) is None
