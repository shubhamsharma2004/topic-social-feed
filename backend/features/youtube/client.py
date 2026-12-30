import logging
import re
from datetime import datetime
from typing import Any

import httpx
from pydantic import SecretStr

from backend.core.exceptions import AppError, InvalidCursorError
from backend.features.unified_feed.domain import (
    FeedItem,
    FeedRequest,
    SortOrder,
    SourceId,
    SourcePage,
)
from backend.shared.clients.http import request_json
from backend.shared.utils.text import html_to_text, web_url

logger = logging.getLogger(__name__)

ORDER = {
    SortOrder.RELEVANCE: "relevance",
    SortOrder.RECENT: "date",
    SortOrder.POPULAR: "viewCount",
}
PAGE_TOKEN = re.compile(r"[\w-]{1,200}", re.ASCII)
QUOTA_REASONS = {"quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"}


class YouTubeSource:
    """Searches videos through the YouTube Data API v3.

    search.list is limited to 100 calls per day by default, so results must be cached.
    """

    id = SourceId.YOUTUBE
    label = "YouTube"

    def __init__(
        self, client: httpx.AsyncClient, base_url: str, api_key: SecretStr, timeout_s: float
    ) -> None:
        self._client = client
        self._base_url = base_url
        self._api_key = api_key
        self._timeout_s = timeout_s

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key.get_secret_value())

    async def search(self, request: FeedRequest, page_token: str | None) -> SourcePage:
        params: dict[str, str | int] = {
            "part": "snippet",
            "type": "video",
            "safeSearch": "moderate",
            # "|" means "or", so several tags still cost a single search.
            "q": "|".join(f'"{tag}"' if " " in tag else tag for tag in request.tags),
            "order": ORDER[request.sort],
            "maxResults": request.limit,
        }
        if since := request.period.starts_at():
            params["publishedAfter"] = since.strftime("%Y-%m-%dT%H:%M:%SZ")
        if page_token is not None:
            if not PAGE_TOKEN.fullmatch(page_token):
                raise InvalidCursorError("This page link is not valid. Start the search again.")
            params["pageToken"] = page_token

        payload = await self._get("search", params)
        results = [r for r in payload.get("items", []) if r.get("id", {}).get("videoId")]
        statistics = await self._statistics([r["id"]["videoId"] for r in results])
        items = [_parse_video(r, statistics.get(r["id"]["videoId"], {})) for r in results]
        return SourcePage(items, next_token=payload.get("nextPageToken"))

    async def _statistics(self, video_ids: list[str]) -> dict[str, dict[str, str]]:
        """View and comment counts are a bonus: without them videos are still worth showing."""
        if not video_ids:
            return {}
        try:
            payload = await self._get("videos", {"part": "statistics", "id": ",".join(video_ids)})
        except AppError as exc:
            logger.warning("YouTube statistics skipped: %s", exc.code)
            return {}
        return {video["id"]: video.get("statistics", {}) for video in payload.get("items", [])}

    async def _get(self, resource: str, params: dict[str, str | int]) -> Any:
        return await request_json(
            self._client,
            f"{self._base_url}/{resource}",
            service=self.label,
            is_rate_limited=_is_quota_error,
            params=params,
            # Sent as a header so the key never appears in a URL.
            headers={"X-Goog-Api-Key": self._api_key.get_secret_value()},
            timeout=self._timeout_s,
        )


def _is_quota_error(response: httpx.Response) -> bool:
    if response.status_code != 403:
        return response.status_code == 429
    try:
        errors = response.json()["error"]["errors"]
        return any(error.get("reason") in QUOTA_REASONS for error in errors)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def _parse_video(result: dict[str, Any], statistics: dict[str, str]) -> FeedItem:
    video_id, snippet = result["id"]["videoId"], result["snippet"]
    thumbnails = snippet.get("thumbnails", {})
    thumbnail = thumbnails.get("medium") or thumbnails.get("default") or {}
    comments = statistics.get("commentCount")
    return FeedItem(
        id=f"yt:{video_id}",
        source=SourceId.YOUTUBE,
        title=html_to_text(snippet["title"]),
        url=f"https://www.youtube.com/watch?v={video_id}",
        author=html_to_text(snippet.get("channelTitle", "")),
        published_at=datetime.fromisoformat(snippet["publishedAt"]),
        popularity=int(statistics.get("viewCount", 0)),
        comments=int(comments) if comments is not None else None,
        summary=html_to_text(snippet.get("description", "")) or None,
        thumbnail_url=web_url(thumbnail.get("url")),
        video_id=video_id,
    )
