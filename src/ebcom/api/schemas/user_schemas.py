# src/ebcom/api/user_schemas.py
from pydantic import BaseModel
from decimal import Decimal
from uuid import UUID


class Money(BaseModel):
    amount: Decimal


class OperationResult(BaseModel):
    id: UUID
    status: str


class BalanceResponse(BaseModel):
    user_id: UUID
    available: Decimal
    locked: Decimal


class TransferResponse(BaseModel):
    debit_id: str
    credit_id: str
    status: str


class ReserveResponse(BaseModel):
    reservation_id: str = None
    status: str


class ReleaseResponse(BaseModel):
    released_amount: str
    remaining_amount: str
    status: str
