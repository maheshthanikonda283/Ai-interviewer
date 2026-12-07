"""Redis client with graceful in-memory fallback for local development."""

import json
import time
from typing import Any, Optional
import redis

from core.config import get_settings

settings = get_settings()


class RedisStore:
    def __init__(self):
        self._client: Optional[redis.Redis] = None
        self._memory: dict[str, tuple[Any, Optional[float]]] = {}
        self.is_redis_available = False
        self._connect()

    def _connect(self):
        try:
            client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
            client.ping()
            self._client = client
            self.is_redis_available = True
        except Exception:
            self._client = None
            self.is_redis_available = False

    def set_json(self, key: str, value: Any, ttl_seconds: Optional[int] = 3600):
        serialized = json.dumps(value)
        if self.is_redis_available and self._client:
            try:
                if ttl_seconds:
                    self._client.setex(key, ttl_seconds, serialized)
                else:
                    self._client.set(key, serialized)
                return
            except Exception:
                pass
        expires_at = (time.time() + ttl_seconds) if ttl_seconds else None
        self._memory[key] = (serialized, expires_at)

    def get_json(self, key: str) -> Optional[Any]:
        if self.is_redis_available and self._client:
            try:
                raw = self._client.get(key)
                return json.loads(raw) if raw else None
            except Exception:
                pass
        entry = self._memory.get(key)
        if not entry:
            return None
        raw, expires_at = entry
        if expires_at and time.time() > expires_at:
            self._memory.pop(key, None)
            return None
        return json.loads(raw)

    def delete(self, key: str):
        if self.is_redis_available and self._client:
            try:
                self._client.delete(key)
            except Exception:
                pass
        self._memory.pop(key, None)

    def incr_with_ttl(self, key: str, ttl_seconds: int) -> int:
        if self.is_redis_available and self._client:
            try:
                val = self._client.incr(key)
                if val == 1:
                    self._client.expire(key, ttl_seconds)
                return int(val)
            except Exception:
                pass
        return 1


redis_store = RedisStore()
