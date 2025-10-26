# src/ebcom/api/api_helpers.py
from functools import wraps
import logging
from uuid import UUID

from fastapi import Depends, HTTPException, Security, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from redis.asyncio import Redis as AsyncRedis
from sqlalchemy.ext.asyncio import AsyncSession

from src.ebcom.adapters.cache.hybrid_idempotency_repo import HybridIdempotencyRepo
from src.ebcom.adapters.db.repo.auth_repo import SqlAuthRepo
from src.ebcom.adapters.db.repo.refresh_repo import RefreshTokenRepo
from src.ebcom.application.auth_services import AuthService
from src.ebcom.application.ledger_services import LedgerService
from src.ebcom.core.config import settings
from src.ebcom.db.session import get_async_session
from src.ebcom.adapters.db.repo.services_repo import SqlAccountRepo, SqlLedgerRepo
from src.ebcom.application.account_services import AccountService
from src.ebcom.core.token import decode_token
from src.ebcom.application.reconciliation_services import ReconciliationService
from src.ebcom.adapters.db.repo.reconcilation_repo import SqlReconciliationRepository


logger = logging.getLogger(__name__)


async def get_redis_client() -> AsyncRedis:
    # use redis.asyncio
    client = AsyncRedis.from_url(settings.redis_url, decode_responses=True)
    try:
        # healthcheck
        await client.ping()
    except Exception:
        logger.warning("redis_unavailable")
    return client


async def get_account_service(
    session: AsyncSession = Depends(get_async_session),
    redis_client: AsyncRedis = Depends(get_redis_client),
) -> AccountService:
    """
    Create and return AccountService with its repositories.
    """
    account_repo = SqlAccountRepo(session)
    ledger_repo = SqlLedgerRepo(session)
    idem_repo = HybridIdempotencyRepo(
        redis_client, session, ttl_seconds=settings.idempotency_ttl_seconds
    )

    return AccountService(account_repo, ledger_repo, idem_repo)


async def get_auth_service(
    session: AsyncSession = Depends(get_async_session),
) -> AuthService:

    account_repo = SqlAccountRepo(session)
    auth_repo = SqlAuthRepo(session)
    refresh_repo = RefreshTokenRepo(session)

    return AuthService(account_repo, auth_repo, refresh_repo)


async def get_ledger_service(
    session: AsyncSession = Depends(get_async_session),
) -> LedgerService:

    account_repo = SqlAccountRepo(session)
    ledger_repo = SqlLedgerRepo(session)

    return LedgerService(account_repo, ledger_repo)


security = HTTPBearer()


# check current User
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security),
    session: AsyncSession = Depends(get_async_session),
):
    token = credentials.credentials
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="token is not access token")
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="invalid token payload")
        repo = SqlAccountRepo(session)
        async with session.begin():
            user = await repo.get_by_user_id(UUID(user_id))
            if not user:
                raise HTTPException(status_code=401, detail="user not found")
            return user
    except JWTError:
        raise HTTPException(status_code=401, detail="invalid token")
    except Exception:
        raise HTTPException(status_code=401, detail="invalid token")


def admin_required(user=Depends(get_current_user)):
    if getattr(user, "role", None) != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    return user


# check authorization
async def authorize_account_access(
    svc: AccountService = Depends(get_account_service),
    user=Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    async with session.begin():
        snapshot = await svc.account_repo.get_snapshot(user_id=user.user_id)
        if snapshot is None:
            raise HTTPException(status_code=404, detail="account not found")

        if user.role != "admin" and str(snapshot.user_id) != str(user.user_id):
            raise HTTPException(status_code=403, detail="forbidden")
        return snapshot


# check idempotency-key existence
async def require_idempotency_key(idempotency_key: str | None = Header(None)):
    if not idempotency_key:
        raise HTTPException(status_code=400, detail="Idempotency-Key header required")
    return idempotency_key


async def get_reconciliation_service(
    session: AsyncSession = Depends(get_async_session),
) -> ReconciliationService:
    """Create and return ReconciliationService"""
    reconciliation_repo = SqlReconciliationRepository(session)
    return ReconciliationService(reconciliation_repo)
