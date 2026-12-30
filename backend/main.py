"""Composition root: builds the app and wires infrastructure into services."""

import logging

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import Settings
from backend.core.exceptions import register_exception_handlers
from backend.features.hacker_news.client import HackerNewsSource
from backend.features.unified_feed.domain import SourceId
from backend.features.unified_feed.router import router as feed_router
from backend.features.unified_feed.service import FeedService
from backend.features.youtube.client import YouTubeSource
from backend.shared.utils.cache import TTLCache

API_PREFIX = "/api/v1"


def create_app(settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    logging.basicConfig(level=settings.log_level)
    # httpx logs full URLs at INFO, which would include users' search terms.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    app = FastAPI(
        title="Topic Social Feed API",
        version="1.0.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    register_exception_handlers(app)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET"]
        )

    client = httpx.AsyncClient(
        transport=transport, headers={"User-Agent": "TopicSocialFeed/1.0"}, follow_redirects=False
    )
    timeout_s = settings.source_timeout_s
    app.state.feed_service = FeedService(
        sources=[
            HackerNewsSource(client, settings.hacker_news_base_url, timeout_s),
            YouTubeSource(client, settings.youtube_base_url, settings.youtube_api_key, timeout_s),
        ],
        caches={
            SourceId.HACKER_NEWS: TTLCache(ttl_s=300),
            # Kept longer because YouTube allows only 100 searches per day by default.
            SourceId.YOUTUBE: TTLCache(ttl_s=3600),
        },
    )
    app.include_router(feed_router, prefix=API_PREFIX)

    @app.get(f"{API_PREFIX}/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app(Settings())
