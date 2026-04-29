"""Minimal async-safe TTL cache for weather service responses."""

import asyncio
import time
from typing import Any

_TTL_SECONDS = 3600  # 1 hour — weather data is fresh enough


class TTLCache:
    def __init__(self, ttl: int = _TTL_SECONDS) -> None:
        self._store: dict[str, tuple[Any, float]] = {}
        self._lock = asyncio.Lock()
        self._ttl = ttl

    def _is_fresh(self, ts: float) -> bool:
        return (time.monotonic() - ts) < self._ttl

    async def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if entry and self._is_fresh(entry[1]):
            return entry[0]
        return None

    async def set(self, key: str, value: Any) -> None:
        async with self._lock:
            self._store[key] = (value, time.monotonic())

    def clear(self) -> None:
        self._store.clear()
