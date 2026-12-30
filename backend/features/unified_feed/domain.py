from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from itertools import chain, zip_longest
from typing import Protocol


class SourceId(StrEnum):
    HACKER_NEWS = "hacker_news"
    YOUTUBE = "youtube"


class SortOrder(StrEnum):
    RELEVANCE = "relevance"
    RECENT = "recent"
    POPULAR = "popular"


@dataclass(frozen=True, slots=True)
class FeedItem:
    id: str
    source: SourceId
    title: str
    url: str
    author: str
    published_at: datetime
    popularity: int  # points or views: comparable only within one source
    comments: int | None = None
    summary: str | None = None
    thumbnail_url: str | None = None
    discussion_url: str | None = None
    video_id: str | None = None


@dataclass(frozen=True, slots=True)
class SourcePage:
    items: list[FeedItem]
    next_token: str | None


class FeedSource(Protocol):
    """A place content comes from. Add a source by implementing this."""

    id: SourceId
    label: str

    @property
    def is_configured(self) -> bool: ...

    async def search(
        self, topic: str, sort: SortOrder, limit: int, page_token: str | None
    ) -> SourcePage: ...


def merge(pages: Sequence[list[FeedItem]], sort: SortOrder) -> list[FeedItem]:
    """Combine results from several sources into one ordering.

    Views and points are not comparable, so popularity is ranked inside each source
    and the sources then take turns. Relevance takes turns in each source's own order.
    """
    if sort is SortOrder.RECENT:
        return sorted(chain.from_iterable(pages), key=lambda i: i.published_at, reverse=True)
    if sort is SortOrder.POPULAR:
        pages = [sorted(page, key=lambda i: i.popularity, reverse=True) for page in pages]
    return [item for turn in zip_longest(*pages) for item in turn if item is not None]
