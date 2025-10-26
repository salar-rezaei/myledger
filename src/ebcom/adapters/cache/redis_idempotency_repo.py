# src/ebcom/adapters/cache/redis_idempotency_repo.py
import json
import asyncio
from typing import Optional, Any
from redis.asyncio import Redis
import logging

logger = logging.getLogger(__name__)


class RedisIdempotencyRepo:
    """
    Async Redis-based idempotency repo.
    Uses SET NX EX to atomically store result if not present.
    """

    def __init__(self, redis_client: Optional[Redis] = None, ttl_seconds: int = 3600):
        self.redis = redis_client
        self.ttl = ttl_seconds

    async def get(self, key: str) -> Optional[dict]:
        if not self.redis:
            logger.warning("redis_client_not_initialized")
            return None
        try:
            raw = await self.redis.get(key)
        except Exception as e:
            logger.exception("redis_get_failed")
            raise
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except Exception:
            logger.exception("redis_deserialize_failed", exc_info=True)
            return None

    async def create(self, key: str, result: dict) -> dict:
        """
        Atomically set result if key not exists.
        Returns the stored value (either new or existing).
        """
        if not self.redis:
            logger.warning("redis_client_not_initialized")
            raise
        data = json.dumps(result)
        try:
            # SET key value NX EX ttl — returns True if set, None/False if not set
            was_set = await self.redis.set(key, data, ex=self.ttl, nx=True)
        except Exception:
            logger.exception("redis_set_failed")
            raise

        if was_set:
            return result

        # key already exists -> return existing value
        raw = await self.redis.get(key)
        if raw is None:
            # raced and expired, treat as created now
            try:
                await self.redis.set(key, data, ex=self.ttl, nx=True)
            except Exception:
                logger.exception("redis_set_retry_failed")
            return result
        try:
            return json.loads(raw)
        except Exception:
            logger.exception("redis_deserialize_existing_failed")
            return result
