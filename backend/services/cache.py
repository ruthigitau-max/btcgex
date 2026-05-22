import time as _time
from typing import Dict, Any, Callable

class CacheStore:
    def __init__(self):
        self._cache: Dict[str, Any] = {}
        self._timestamps: Dict[str, float] = {}

    def get(self, key: str, ttl: int = 30) -> Any:
        now = _time.time()
        if key in self._cache and now - self._timestamps.get(key, 0) < ttl:
            return self._cache[key]
        return None

    def set(self, key: str, value: Any, ttl: int = 30):
        self._cache[key] = value
        self._timestamps[key] = _time.time()

    def cached_fetch(self, key: str, fetcher: Callable, ttl: int = 30) -> Any:
        val = self.get(key, ttl)
        if val is not None:
            return val
        
        result = fetcher()
        self.set(key, result, ttl)
        return result

# Singleton instance for the entire app
cache_store = CacheStore()
