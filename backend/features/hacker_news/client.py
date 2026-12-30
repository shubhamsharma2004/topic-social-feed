import asyncio
from datetime import UTC, datetime
from math import ceil
from typing import Any

import httpx

from backend.core.exceptions import InvalidCursorError
from backend.features.unified_feed.domain import (
    FeedItem,
    FeedRequest,
    SortOrder,
    SourceId,
    SourcePage,
    merge,
)
from backend.shared.clients.http import request_json
from backend.shared.utils.text import html_to_text, web_url


class HackerNewsSource:
    """Searches stories through Algolia's public Hacker News API."""

    id = SourceId.HACKER_NEWS
    label = "Hacker News"
    is_configured = True  # needs no key

    def __init__(self, client: httpx.AsyncClient, base_url: str, timeout_s: float) -> None:
        self._client = client
        self._base_url = base_url
        self._timeout_s = timeout_s

    async def search(self, request: FeedRequest, page_token: str | None) -> SourcePage:
        """This API has no "any of these words" search, so each tag is its own request."""
        page = _parse_page(page_token)
        limit = ceil(request.limit / len(request.tags))
        payloads = await asyncio.gather(
            *(self._search_tag(tag, request, limit, page) for tag in request.tags)
        )
        per_tag = [
            [item for item in map(_parse_story, payload.get("hits", [])) if item]
            for payload in payloads
        ]
        # A story can match several tags.
        items = {item.id: item for item in merge(per_tag, request.sort)}
        has_more = any(page + 1 < payload.get("nbPages", 0) for payload in payloads)
        return SourcePage(list(items.values()), next_token=str(page + 1) if has_more else None)

    async def _search_tag(self, tag: str, request: FeedRequest, limit: int, page: int) -> Any:
        params: dict[str, str | int] = {
            "query": tag,
            "tags": "story",
            "hitsPerPage": limit,
            "page": page,
        }
        if since := request.period.starts_at():
            params["numericFilters"] = f"created_at_i>{int(since.timestamp())}"
        path = "search_by_date" if request.sort is SortOrder.RECENT else "search"
        return await request_json(
            self._client,
            f"{self._base_url}/{path}",
            service=self.label,
            params=params,
            timeout=self._timeout_s,
        )


def _parse_page(token: str | None) -> int:
    if token is None:
        return 0
    if not (token.isascii() and token.isdigit() and len(token) <= 4):
        raise InvalidCursorError("This page link is not valid. Start the search again.")
    return int(token)


def _parse_story(hit: dict[str, Any]) -> FeedItem | None:
    if not hit.get("title") or not hit.get("created_at_i"):
        return None
    discussion_url = f"https://news.ycombinator.com/item?id={hit['objectID']}"
    return FeedItem(
        id=f"hn:{hit['objectID']}",
        source=SourceId.HACKER_NEWS,
        title=hit["title"],
        url=web_url(hit.get("url")) or discussion_url,
        author=hit.get("author") or "unknown",
        published_at=datetime.fromtimestamp(hit["created_at_i"], UTC),
        popularity=hit.get("points") or 0,
        comments=hit.get("num_comments") or 0,
        summary=html_to_text(hit.get("story_text") or "") or None,
        discussion_url=discussion_url,
    )
