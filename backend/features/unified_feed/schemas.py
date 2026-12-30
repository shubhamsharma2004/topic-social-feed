from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from backend.features.unified_feed.domain import Period, SortOrder, SourceId
from backend.features.unified_feed.service import SourceState
from backend.features.unified_feed.topic import MAX_TAGS, parse_tags


class FeedQuery(BaseModel):
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)] = (
        Field(description="Keywords or tags, separated by commas. Items matching any are returned")
    )
    source: SourceId | None = Field(default=None, description="Omit for every source")
    sort: SortOrder = SortOrder.RELEVANCE
    period: Period = Field(default=Period.MONTH, description="How recent items must be")
    limit: int = Field(default=12, ge=1, le=25, description="Results per source")
    cursor: str | None = Field(default=None, min_length=1, max_length=600)

    @field_validator("q")
    @classmethod
    def check_tags(cls, value: str) -> str:
        if not 1 <= len(parse_tags(value)) <= MAX_TAGS:
            raise ValueError(f"Enter between 1 and {MAX_TAGS} topics, separated by commas")
        return value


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

    tags: list[str]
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
