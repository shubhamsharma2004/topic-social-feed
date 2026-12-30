"""Turns what the user typed into clean search tags."""

import re

MAX_TAGS = 5

# Words about the request rather than the topic. Sources match every word, so leaving
# them in makes "latest AI updates" miss almost everything about AI.
FILLER = set(
    "latest recent new newest news update updates trending today top content posts videos "
    "about on the a an in of show me find".split()
)


def parse_tags(text: str) -> tuple[str, ...]:
    """Split on commas and hashtags: "#AI, climate tech" gives ("AI", "climate tech")."""
    tags: dict[str, str] = {}
    for part in re.split(r"[,#]", text):
        if tag := _clean(part):
            tags.setdefault(tag.casefold(), tag)
    return tuple(tags.values())


def _clean(part: str) -> str:
    # Quotes and pipes are search operators on YouTube.
    words = re.sub(r'["|]', " ", part).split()
    kept = [word for word in words if word.casefold() not in FILLER]
    return " ".join(kept or words)
