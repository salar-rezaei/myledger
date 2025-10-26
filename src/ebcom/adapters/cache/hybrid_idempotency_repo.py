# src/ebcom/adapters/cache/hybrid_idempotency.py
import asyncio
import json
import logging
from typing import Optional
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession
from .sql_idempotency_repo import SqlIdempotencyRepo
from .redis_idempotency_repo import RedisIdempotencyRepo

logger = logging.getLogger(__name__)


class HybridIdempotencyRepo:
    """
    Hybrid repo:
      - try Redis for fast path (get/create)
      - fallback to SQL on Redis errors
      - for in-transaction operations use SQL
    """

    def __init__(
        self, redis_client: Redis, sql_session: AsyncSession, ttl_seconds: int = 3600
    ):
        self.redis_repo = RedisIdempotencyRepo(redis_client, ttl_seconds)
        self.sql_repo = SqlIdempotencyRepo(sql_session)
        self.redis = redis_client
        self.session = sql_session
        self.ttl = ttl_seconds

    # non-tx operations (fast path)
    async def get(self, key: str) -> Optional[dict]:
        try:
            print({"redis": await self.redis_repo.get(key)})
            return await self.redis_repo.get(key)
        except Exception:
            # redis down -> fallback to SQL
            logger.warning("redis_get_failed_fallback_to_sql")
            print({"sql": await self.sql_repo.get(key)})
            return await self.sql_repo.get(key)

    async def create(self, key: str, result: dict) -> dict:
        """
        Prefer Redis atomic set; if Redis unavailable, fallback to SQL create
        """
        try:
            stored = await self.redis_repo.create(key, result)
            return stored
        except Exception:
            logger.warning("redis_create_failed_fallback_to_sql")
            # fallback
            rec = await self.sql_repo.create(key, result)
            try:
                return json.loads(rec.result)
            except Exception:
                return result

    # in-transaction operations
    async def get_in_tx(self, session: AsyncSession, key: str) -> Optional[dict]:
        # use SQL inside transaction
        return await self.sql_repo.get(key)

    async def set_in_tx(self, session: AsyncSession, key: str, result: dict):
        """
        Store in SQL Also arrange for Redis to be set after successful commit
        """
        rec = await self.sql_repo.create(key, result)

        sync_sess = session.sync_session

        def _after_commit(s):
            # schedule async write to redis
            async def _do_set():
                try:
                    await self.redis.set(key, json.dumps(result), ex=self.ttl, nx=False)
                except Exception:
                    logger.exception("redis_set_after_commit_failed")

            asyncio.create_task(_do_set())

        # add the listener to sync session
        from sqlalchemy import event

        event.listen(sync_sess, "after_commit", _after_commit)
        return rec
