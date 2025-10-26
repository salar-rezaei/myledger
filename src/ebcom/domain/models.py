# src/ebcom/domain/orm_models.py
from pydantic import BaseModel
from typing import Optional, Dict, Any
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID, uuid4
from enum import Enum
from datetime import datetime


class EntryType(str, Enum):
    DEBIT = "debit"
    CREDIT = "credit"


@dataclass
class LedgerEntry:
    id: UUID
    user_id: UUID
    contra_user_id: UUID
    amount: Decimal
    type: EntryType
    description: str = ""

    @staticmethod
    def create(user_id, contra_user_id, amount, type_, description=""):
        return LedgerEntry(
            id=uuid4(),
            user_id=user_id,
            contra_user_id=contra_user_id,
            amount=amount,
            type=type_,
            description=description,
        )


class LedgerItem(BaseModel):
    id: UUID
    user_id: UUID
    contra_account_id: Optional[UUID]
    amount: Decimal
    type: str
    description: Optional[str]
    created_at: Optional[datetime]

    model_config = {"from_attributes": True}


@dataclass()
class LedgerListResponse:
    total: int
    limit: int
    offset: int
    items: list[LedgerItem]


@dataclass
class Reservation:
    id: UUID
    user_id: UUID
    amount: Decimal
    reason: str = ""


@dataclass
class AccountSnapshot:
    user_id: UUID
    available: Decimal
    locked: Decimal


class ReconciliationReport(BaseModel):
    is_balanced: bool
    total_available_assets: Decimal
    total_ledger_balance: Decimal
    total_reserved: Decimal
    discrepancy: Optional[Decimal] = None
    message: str


class DetailedReconciliationReport(BaseModel):
    is_balanced: bool
    totals: Dict[str, Decimal]
    user_breakdown: Dict[str, Any]
    message: str


class UserReconciliationReport(BaseModel):
    user_id: UUID
    user_name: str
    calculated_available: Decimal
    actual_available: Decimal
    total_reserved: Decimal
    is_balanced: bool
    discrepancy: Optional[Decimal] = None
