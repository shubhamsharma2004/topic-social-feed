from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.features.unified_feed.schemas import (
    FeedQuery,
    FeedResponse,
    SourceOut,
    SourcesResponse,
)
from backend.features.unified_feed.service import FeedService

router = APIRouter(prefix="/feed", tags=["feed"])


def get_service(request: Request) -> FeedService:
    return request.app.state.feed_service


Service = Annotated[FeedService, Depends(get_service)]


@router.get("/search")
async def search_feed(
    query: Annotated[FeedQuery, Query()], service: Service, response: Response
) -> FeedResponse:
    """Search a topic across sources. `sources` reports any that could not answer."""
    feed = await service.search(query.q, query.source, query.sort, query.limit, query.cursor)
    # A partial feed is not cached, so a recovered source shows up straight away.
    response.headers["Cache-Control"] = (
        "public, max-age=0, s-maxage=900" if feed.is_complete else "no-store"
    )
    return FeedResponse.model_validate(feed)


@router.get("/sources")
async def list_sources(service: Service) -> SourcesResponse:
    """List content sources and whether each one is ready to use."""
    return SourcesResponse(sources=[SourceOut.model_validate(s) for s in service.sources])
