"""Turn a pasted YouTube, Vimeo or Mux link into an address for an embedded player."""

import re
from typing import NamedTuple
from urllib.parse import parse_qs, urlsplit

from django.core.exceptions import ValidationError


class Video(NamedTuple):
    provider: str
    embed_url: str


def parse_video_url(url: str) -> Video | None:
    """Return the video, or None if the link isn't one we can embed."""
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.").removeprefix("m.")
    path = parts.path.rstrip("/")
    query = parse_qs(parts.query)

    if host in {"youtube.com", "youtube-nocookie.com", "youtu.be"}:
        if host == "youtu.be":
            video_id = path.removeprefix("/")
        elif path == "/watch":
            video_id = query.get("v", [""])[0]
        else:
            match = re.fullmatch(r"/(?:embed|shorts|live)/([^/]+)", path)
            video_id = match[1] if match else ""
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return Video(
                "youtube", f"https://www.youtube-nocookie.com/embed/{video_id}"
            )

    elif host in {"vimeo.com", "player.vimeo.com"}:
        # Unlisted videos carry a hash, as /<id>/<hash> or ?h=<hash>.
        match = re.fullmatch(r"/(?:video/)?([0-9]+)(?:/([0-9a-f]+))?", path)
        if match:
            video_hash = match[2] or query.get("h", [""])[0]
            suffix = f"?h={video_hash}" if video_hash.isalnum() else ""
            return Video("vimeo", f"https://player.vimeo.com/video/{match[1]}{suffix}")

    elif host in {"player.mux.com", "stream.mux.com"}:
        match = re.fullmatch(r"/([A-Za-z0-9]+)(?:\.m3u8)?", path)
        if match:
            return Video("mux", f"https://player.mux.com/{match[1]}")

    return None


def validate_video_url(url: str) -> None:
    if parse_video_url(url) is None:
        raise ValidationError("Use a link to a YouTube, Vimeo or Mux video.")
