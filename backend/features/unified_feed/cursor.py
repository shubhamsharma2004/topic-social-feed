"""Opaque paging cursor: remembers where each source should continue."""

import base64
import binascii
import json

from backend.core.exceptions import InvalidCursorError
from backend.features.unified_feed.domain import SourceId

Positions = dict[SourceId, str]


def encode(positions: Positions) -> str | None:
    """No remaining positions means there are no more pages."""
    if not positions:
        return None
    return base64.urlsafe_b64encode(json.dumps(positions).encode()).decode()


def decode(cursor: str) -> Positions:
    try:
        raw = json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))
        positions = {SourceId(source): token for source, token in raw.items()}
        if not all(isinstance(token, str) for token in positions.values()):
            raise ValueError("tokens must be strings")
    except (binascii.Error, ValueError, AttributeError) as exc:
        raise InvalidCursorError("This page link is not valid. Start the search again.") from exc
    return positions
