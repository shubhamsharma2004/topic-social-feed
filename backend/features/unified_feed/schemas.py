from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from backend.features.unified_feed.domain import SortOrder, SourceId
from backend.features.unified_feed.service import SourceState


class FeedQuery(BaseModel):
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    source: SourceId | None = Field(default=None, description="Omit for every source")
    sort: SortOrder = SortOrder.RELEVANCE
    limit: int = Field(default=12, ge=1, le=25, description="Results per source")
    cursor: str | None = Field(default=None, min_length=1, max_length=600)


class FeedItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source: SourceId
    title: str
    url: str
    author: str
    published_at: datetime
    popularity: int
    comments: int | None
    summary: str | None
    thumbnail_url: str | None
    discussion_url: str | None
    video_id: str | None


class SourceReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: SourceId
    label: str
    state: SourceState
    message: str | None


class FeedResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    items: list[FeedItemOut]
    sources: list[SourceReportOut]
    next_cursor: str | None


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: SourceId
    label: str
    is_configured: bool


class SourcesResponse(BaseModel):
    sources: list[SourceOut]
