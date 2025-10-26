from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from uuid import UUID

from src.ebcom.core.logging import logger
from src.ebcom.api.api_helpers import get_ledger_service
from src.ebcom.domain.models import LedgerListResponse
from src.ebcom.application.ledger_services import LedgerService
from src.ebcom.adapters.db.repo.services_repo import get_async_session
from src.ebcom.api.schemas.ledger_schemas import (
    ReconciliationResponse,
    DetailedReconciliationResponse,
    UserReconciliationResponse,
)
from src.ebcom.api.api_helpers import admin_required, get_reconciliation_service
from src.ebcom.application.reconciliation_services import ReconciliationService

router = APIRouter()


# -------------------- Ledger for Admin --------------------


@router.get(
    "/ledger", response_model=LedgerListResponse, dependencies=[Depends(admin_required)]
)
async def list_ledger(
    user_id: UUID,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    type: Optional[str] = Query(None, description="debit or credit"),
    order_by: Optional[str] = Query("created_at"),
    order_dir: Optional[str] = Query("desc"),
    svc: LedgerService = Depends(get_ledger_service),
    session: AsyncSession = Depends(get_async_session),
):
    try:
        async with session.begin():
            return await svc.list_ledgers(
                limit, offset, type, user_id, order_by, order_dir
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("ledger_list", exc_info=True, err=str(e))
        raise HTTPException(status_code=400, detail=str(e))


# -------------------- Reconciliation for Admin --------------------


@router.get(
    "/reconciliation",
    response_model=ReconciliationResponse,
    dependencies=[Depends(admin_required)],
)
async def reconciliation_report(
    session: AsyncSession = Depends(get_async_session),
    reconciliation_service: ReconciliationService = Depends(get_reconciliation_service),
):
    """Reconciliation report"""
    try:
        async with session.begin():
            report = await reconciliation_service.get_system_reconciliation()
            return ReconciliationResponse(**report.model_dump())
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{str(e)}")


@router.get(
    "/reconciliation/detailed",
    response_model=DetailedReconciliationResponse,
    dependencies=[Depends(admin_required)],
)
async def detailed_reconciliation_report(
    session: AsyncSession = Depends(get_async_session),
    reconciliation_service: ReconciliationService = Depends(get_reconciliation_service),
):
    """Reconciliation report in detail"""
    # try:
    async with session.begin():
        report = await reconciliation_service.get_detailed_reconciliation()
        return DetailedReconciliationResponse(**report.model_dump())
    # except Exception as e:
    #     raise HTTPException(status_code=500, detail=f"{str(e)}")


@router.get(
    "/reconciliation/user/{user_id}",
    response_model=UserReconciliationResponse,
    dependencies=[Depends(admin_required)],
)
async def user_reconciliation_report(
    user_id: UUID,
    session: AsyncSession = Depends(get_async_session),
    reconciliation_service: ReconciliationService = Depends(get_reconciliation_service),
):
    """Reconciliation report for a user"""
    try:
        async with session.begin():
            report = await reconciliation_service.get_user_reconciliation(user_id)
            return UserReconciliationResponse(**report.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{str(e)}")
