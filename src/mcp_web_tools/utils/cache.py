"""Simple in-memory caching with TTL support."""

import time
from typing import Any


class SimpleCache:
    """Simple in-memory cache with time-to-live (TTL) support."""

    def __init__(self, default_ttl: int = 3600):
        """Initialize cache with default TTL in seconds (default: 1 hour).

        Args:
            default_ttl: Default time-to-live in seconds for cache entries
        """
        self._cache: dict[str, tuple[Any, float]] = {}
        self._default_ttl = default_ttl

    def get(self, key: str) -> Any | None:
        """Retrieve value from cache if it exists and hasn't expired.

        Args:
            key: Cache key to retrieve

        Returns:
            Cached value if found and not expired, None otherwise
        """
        if key not in self._cache:
            return None

        value, expiry = self._cache[key]

        if time.time() > expiry:
            # Entry has expired, remove it
            del self._cache[key]
            return None

        return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Store value in cache with optional custom TTL.

        Args:
            key: Cache key to store under
            value: Value to cache
            ttl: Optional custom TTL in seconds (uses default if not specified)
        """
        ttl = ttl if ttl is not None else self._default_ttl
        expiry = time.time() + ttl
        self._cache[key] = (value, expiry)

    def clear(self) -> None:
        """Clear all entries from the cache."""
        self._cache.clear()

    def cleanup_expired(self) -> int:
        """Remove all expired entries from cache.

        Returns:
            Number of expired entries removed
        """
        current_time = time.time()
        expired_keys = [key for key, (_, expiry) in self._cache.items() if current_time > expiry]

        for key in expired_keys:
            del self._cache[key]

        return len(expired_keys)


# Global cache instance
_global_cache = SimpleCache()


def get_cache() -> SimpleCache:
    """Get the global cache instance.

    Returns:
        Global SimpleCache instance
    """
    return _global_cache
