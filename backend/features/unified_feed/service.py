import asyncio
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from backend.core.exceptions import AppError, InvalidCursorError
from backend.features.unified_feed import cursor as cursors
from backend.features.unified_feed.domain import (
    FeedItem,
    FeedRequest,
    FeedSource,
    SourceId,
    SourcePage,
    merge,
)
from backend.shared.utils.cache import TTLCache

logger = logging.getLogger(__name__)


class SourceState(StrEnum):
    OK = "ok"
    FAILED = "failed"
    NOT_CONFIGURED = "not_configured"


@dataclass(frozen=True, slots=True)
class SourceReport:
    id: SourceId
    label: str
    state: SourceState
    message: str | None = None


@dataclass(frozen=True, slots=True)
class Feed:
    items: list[FeedItem]
    sources: list[SourceReport]
    next_cursor: str | None

    @property
    def is_complete(self) -> bool:
        return all(report.state is not SourceState.FAILED for report in self.sources)


class FeedService:
    def __init__(
        self, sources: Sequence[FeedSource], caches: Mapping[SourceId, TTLCache[SourcePage]]
    ) -> None:
        self._sources = sources
        self._caches = caches

    @property
    def sources(self) -> Sequence[FeedSource]:
        return self._sources

    async def search(
        self,
        request: FeedRequest,
        source_id: SourceId | None,
        cursor: str | None,
    ) -> Feed:
        """Search every requested source at once and merge what comes back.

        One failing source is reported next to the others' results. The call fails only
        when no source could answer.
        """
        positions = cursors.decode(cursor) if cursor else {}
        requested = [
            source
            for source in self._sources
            if source_id in (None, source.id) and (not cursor or source.id in positions)
        ]
        active = [source for source in requested if source.is_configured]
        outcomes = await asyncio.gather(
            *(self._load(s, request, positions.get(s.id)) for s in active),
            return_exceptions=True,
        )

        pages: list[list[FeedItem]] = []
        next_positions: cursors.Positions = {}
        failures: dict[SourceId, AppError] = {}
        for source, outcome in zip(active, outcomes, strict=True):
            if isinstance(outcome, SourcePage):
                pages.append(outcome.items)
                if outcome.next_token:
                    next_positions[source.id] = outcome.next_token
            elif isinstance(outcome, AppError) and not isinstance(outcome, InvalidCursorError):
                failures[source.id] = outcome
            else:
                raise outcome

        if active and len(failures) == len(active):
            raise next(iter(failures.values()))
        return Feed(
            items=merge(pages, request.sort),
            sources=[_report(source, failures.get(source.id)) for source in requested],
            next_cursor=cursors.encode(next_positions),
        )

    async def _load(
        self, source: FeedSource, request: FeedRequest, token: str | None
    ) -> SourcePage:
        return await self._caches[source.id].get_or_load(
            (
                tuple(map(str.casefold, request.tags)),
                request.sort,
                request.period,
                request.limit,
                token,
            ),
            lambda: source.search(request, token),
        )


def _report(source: FeedSource, failure: AppError | None) -> SourceReport:
    if not source.is_configured:
        message = f"{source.label} is not set up on this server."
        return SourceReport(source.id, source.label, SourceState.NOT_CONFIGURED, message)
    if failure:
        return SourceReport(source.id, source.label, SourceState.FAILED, failure.message)
    return SourceReport(source.id, source.label, SourceState.OK)
