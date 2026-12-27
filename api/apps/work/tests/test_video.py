import pytest
from django.core.exceptions import ValidationError

from apps.work.video import parse_video_url, validate_video_url

YOUTUBE = ("youtube", "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ")


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", YOUTUBE),
        ("https://m.youtube.com/watch?t=5&v=dQw4w9WgXcQ", YOUTUBE),
        ("https://youtu.be/dQw4w9WgXcQ?si=abc", YOUTUBE),
        ("https://youtube.com/shorts/dQw4w9WgXcQ", YOUTUBE),
        ("https://www.youtube.com/embed/dQw4w9WgXcQ", YOUTUBE),
        (
            "https://vimeo.com/76979871",
            ("vimeo", "https://player.vimeo.com/video/76979871"),
        ),
        (
            "https://vimeo.com/76979871/8272103f6e",
            ("vimeo", "https://player.vimeo.com/video/76979871?h=8272103f6e"),
        ),
        (
            "https://player.vimeo.com/video/76979871?h=8272103f6e",
            ("vimeo", "https://player.vimeo.com/video/76979871?h=8272103f6e"),
        ),
        (
            "https://stream.mux.com/a4nOgmxGWg6gULfcBbAa00gXyfcwPnAFldF8RdsNyk8M.m3u8",
            (
                "mux",
                "https://player.mux.com/a4nOgmxGWg6gULfcBbAa00gXyfcwPnAFldF8RdsNyk8M",
            ),
        ),
    ],
)
def test_supported_links(url, expected):
    assert parse_video_url(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://www.tiktok.com/@example/video/1",
        "https://youtube.com/@example",
        "https://youtube.com/watch",
        "https://youtube.com.example.com/watch?v=dQw4w9WgXcQ",
        "https://vimeo.com/about",
        "https://youtu.be/<script>",
        "not a link",
    ],
)
def test_other_links_are_rejected(url):
    with pytest.raises(ValidationError, match="YouTube, Vimeo or Mux"):
        validate_video_url(url)
