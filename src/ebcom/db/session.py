# src/ebcom/db/session.py
from typing import Any, AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from src.ebcom.core.config import settings

_async_engine = create_async_engine(settings.database_url, future=True, echo=False)

AsyncSessionLocal = sessionmaker(
    bind=_async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    future=True,
    autobegin=False,
)


async def get_async_session() -> AsyncGenerator[Any, Any]:
    async with AsyncSessionLocal() as session:
        yield session


def get_sync_engine():
    from sqlalchemy import create_engine

    sync_url = settings.database_url.replace("+asyncpg", "")
    return create_engine(sync_url)
