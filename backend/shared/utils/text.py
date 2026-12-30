import html
import re
from urllib.parse import urlsplit

_BREAKS = re.compile(r"<(?:p|br)\s*/?>", re.IGNORECASE)
_TAGS = re.compile(r"<[^>]+>")


def html_to_text(value: str) -> str:
    """Reduce simple API markup to plain text. The UI never renders external HTML."""
    return html.unescape(_TAGS.sub("", _BREAKS.sub("\n", value))).strip()


def web_url(value: str | None) -> str | None:
    """Accept only http(s) links, since they come from user submissions."""
    if not value:
        return None
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    return value if parsed.scheme in ("http", "https") and parsed.hostname else None
