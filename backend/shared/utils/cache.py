import asyncio
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Hashable


class TTLCache[T]:
    """Small in-memory cache that also merges identical concurrent requests.

    On Vercel this lives only as long as one warm function instance. It supplements
    the CDN cache (see Cache-Control in the routers) and must never hold required state.
    """

    def __init__(self, ttl_s: float, max_entries: int = 256) -> None:
        self._ttl_s = ttl_s
        self._max_entries = max_entries
        self._entries: OrderedDict[Hashable, tuple[float, T]] = OrderedDict()
        self._locks: dict[Hashable, asyncio.Lock] = {}

    def _get(self, key: Hashable) -> tuple[bool, T | None]:
        entry = self._entries.get(key)
        if entry is None or entry[0] < time.monotonic():
            return False, None
        return True, entry[1]

    async def get_or_load(self, key: Hashable, load: Callable[[], Awaitable[T]]) -> T:
        found, value = self._get(key)
        if found:
            return value  # type: ignore[return-value]

        lock = self._locks.setdefault(key, asyncio.Lock())
        try:
            async with lock:
                found, value = self._get(key)
                if found:
                    return value  # type: ignore[return-value]
                loaded = await load()  # failures propagate and are not cached
                self._entries[key] = (time.monotonic() + self._ttl_s, loaded)
                self._entries.move_to_end(key)
                while len(self._entries) > self._max_entries:
                    self._entries.popitem(last=False)
                return loaded
        finally:
            if not lock.locked():
                self._locks.pop(key, None)
