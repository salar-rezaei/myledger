# src/ebcom/api/ledger_schemas.py
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from uuid import UUID
from decimal import Decimal
from datetime import datetime


class LedgerItem(BaseModel):
    id: UUID
    account_id: UUID
    contra_account_id: Optional[UUID]
    amount: Decimal
    type: str
    description: Optional[str]
    created_at: datetime

    class Config:
        orm_mode = True


class LedgerListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[LedgerItem]


class ReconciliationResponse(BaseModel):
    is_balanced: bool
    total_available_assets: Decimal
    total_ledger_balance: Decimal
    total_reserved: Decimal
    discrepancy: Optional[Decimal] = None
    message: str


class DetailedReconciliationResponse(BaseModel):
    is_balanced: bool
    totals: Dict[str, Decimal]
    user_breakdown: Dict[str, Any]
    message: str


class UserReconciliationResponse(BaseModel):
    user_id: UUID
    user_name: str
    calculated_available: Decimal
    actual_available: Decimal
    total_reserved: Decimal
    is_balanced: bool
    discrepancy: Optional[Decimal] = None
