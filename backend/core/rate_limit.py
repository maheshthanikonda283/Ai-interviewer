"""Simple sliding-window rate limiter using Redis or in-memory fallback."""

import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request, status

from database.redis_client import redis_store


class RateLimiter:
    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._memory_buckets: dict[str, deque] = defaultdict(deque)

    def check(self, request: Request, key_prefix: str = "api"):
        client_ip = request.client.host if request.client else "unknown"
        key = f"rl:{key_prefix}:{client_ip}"
        now = time.time()

        if redis_store.is_redis_available:
            count = redis_store.incr_with_ttl(key, self.window_seconds)
            if count > self.max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please try again shortly.",
                )
            return

        bucket = self._memory_buckets[key]
        while bucket and bucket[0] < now - self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again shortly.",
            )
        bucket.append(now)


api_rate_limiter = RateLimiter(max_requests=120, window_seconds=60)
auth_rate_limiter = RateLimiter(max_requests=25, window_seconds=60)
