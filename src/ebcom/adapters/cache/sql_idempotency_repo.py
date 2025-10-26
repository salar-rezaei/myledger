# src/ebcom/adapters/db/sql_idempotency_repo.py
import json
from typing import Optional
import logging
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.ebcom.adapters.db.orm.orm_models import Idempotency


logger = logging.getLogger(__name__)


class SqlIdempotencyRepo:
    """
    DB-backed idempotency store
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, key: str) -> Optional[dict]:
        """
        Get a record from DB
        """
        try:
            res = await self.session.execute(
                select(Idempotency).where(Idempotency.key == key)
            )
            record = res.scalar_one_or_none()
            if not record:
                return None
            return json.loads(record.result)
        except Exception:
            logger.exception("sql_idem_get_failed")
            raise

    async def create(self, key: str, result: dict):
        """
        Create a record in DB
        """
        try:
            record = Idempotency(key=key, result=json.dumps(result))
            self.session.add(record)
            await self.session.flush()
            return record

        except Exception:
            logger.exception("sql_idem_create_failed")
            raise
