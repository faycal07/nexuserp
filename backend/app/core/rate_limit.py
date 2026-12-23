from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Protocol


class RateLimitStore(Protocol):
    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int, int]:
        """Return (allowed, remaining, reset_timestamp_seconds)."""
        ...


class InMemorySlidingWindowStore:
    """Thread-safe sliding window rate limiter suitable for single-node deployments.

    For multi-replica horizontal scaling behind a load balancer, plug in a
    Redis-backed store implementing `RateLimitStore` using `REDIS_URL`.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._last_cleanup = time.monotonic()

    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        epoch_reset = int(time.time()) + window_seconds

        with self._lock:
            # Periodic stale-bucket eviction to keep memory bounded
            if now - self._last_cleanup > 300:
                stale_keys = [
                    k for k, q in self._buckets.items() if not q or q[-1] < now - 3600
                ]
                for k in stale_keys:
                    del self._buckets[k]
                self._last_cleanup = now

            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, int(bucket[0] + window_seconds - now))
                return False, 0, int(time.time()) + retry_after

            bucket.append(now)
            remaining = max(0, limit - len(bucket))
            return True, remaining, epoch_reset


rate_limit_store = InMemorySlidingWindowStore()
