# src/ebcom/api/user_routes.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.ebcom.core.logging import logger
from src.ebcom.application.account_services import AccountService
from src.ebcom.api.api_helpers import (
    get_account_service,
    get_current_user,
    get_async_session,
    require_idempotency_key,
    authorize_account_access,
)
from src.ebcom.api.schemas.user_schemas import *

router = APIRouter()


# -------------------- Deposit --------------------
@router.post("/accounts/deposit", response_model=OperationResult)
async def deposit(
    payload: Money,
    user=Depends(get_current_user),
    idempotency_key: str = Depends(require_idempotency_key),
    session: AsyncSession = Depends(get_async_session),
    svc: AccountService = Depends(get_account_service),
    snapshot=Depends(authorize_account_access),
):
    try:
        user_id: UUID = user.user_id
        async with session.begin():
            entry = await svc.deposit(user_id, payload.amount, idempotency_key)
        return {"id": entry.get("entry_id"), "status": "ok"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("deposit_error", exc_info=True, err=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# -------------------- Withdraw --------------------
@router.post("/accounts/withdraw", response_model=OperationResult)
async def withdraw(
    payload: Money,
    idempotency_key: str = Depends(require_idempotency_key),
    svc: AccountService = Depends(get_account_service),
    user=Depends(get_current_user),
    snapshot=Depends(authorize_account_access),
    session: AsyncSession = Depends(get_async_session),
):
    try:
        user_id: UUID = user.user_id
        async with session.begin():
            entry = await svc.withdraw(user_id, payload.amount, idempotency_key)
        return {"id": entry.get("entry_id"), "status": "ok"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("withdraw_error", exc_info=True, err=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# -------------------- Transfer --------------------
@router.post("/transfer", response_model=TransferResponse)
async def transfer(
    to_account: UUID,
    payload: Money,
    idempotency_key: str = Depends(require_idempotency_key),
    svc: AccountService = Depends(get_account_service),
    user=Depends(get_current_user),
    snapshot=Depends(authorize_account_access),
    session: AsyncSession = Depends(get_async_session),
):
    try:
        from_account: UUID = user.user_id

        async with session.begin():
            entries = await svc.transfer(
                from_account, to_account, payload.amount, idempotency_key
            )
        return {
            "debit_id": entries.get("debit_entry_id"),
            "credit_id": entries.get("credit_entry_id"),
            "status": "ok",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("transfer_error", exc_info=True, err=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# -------------------- Reserve --------------------
@router.post("/accounts/reserve", response_model=ReserveResponse)
async def reserve(
    payload: Money,
    idempotency_key: str = Depends(require_idempotency_key),
    svc: AccountService = Depends(get_account_service),
    user=Depends(get_current_user),
    snapshot=Depends(authorize_account_access),
    session: AsyncSession = Depends(get_async_session),
):
    try:
        user_id: UUID = user.user_id
        async with session.begin():
            entry = await svc.reserve(user_id, payload.amount, idempotency_key)
        return {"reservation_id": entry.get("reservation_id"), "status": "reserved"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("reserve_error", exc_info=True, err=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# -------------------- Release --------------------
@router.post("/accounts/release", response_model=ReleaseResponse)
async def release(
    payload: Money,
    idempotency_key: str = Depends(require_idempotency_key),
    svc: AccountService = Depends(get_account_service),
    user=Depends(get_current_user),
    snapshot=Depends(authorize_account_access),
    session: AsyncSession = Depends(get_async_session),
):
    try:
        user_id: UUID = user.user_id
        async with session.begin():
            entry = await svc.release(user_id, payload.amount, idempotency_key)
        return {
            "released_amount": entry.get("released_amount"),
            "remaining_amount": entry.get("remaining_amount"),
            "status": "released",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("release_error", exc_info=True, err=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# -------------------- Balance --------------------
@router.get("/accounts/balance", response_model=BalanceResponse)
async def balance(
    svc=Depends(authorize_account_access),
):
    try:
        return {
            "user_id": svc.user_id,
            "available": svc.available,
            "locked": svc.locked,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("balance_error", exc_info=True, err=str(e))
        raise HTTPException(status_code=400, detail=str(e))
