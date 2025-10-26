# src/ebcom/adapters/db/services_repo.py
from typing import List, Optional

from sqlalchemy import select, func, and_, asc, desc
from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal
from uuid import UUID
from fastapi import Depends
from src.ebcom.adapters.db.orm.orm_models import (
    Ledger,
    Account,
    Reservation,
    Idempotency,
    EntryTypeEnum,
)
from src.ebcom.db.session import get_async_session
from src.ebcom.domain.exeptions import IncorrectValueError
from src.ebcom.domain.models import AccountSnapshot, LedgerEntry, EntryType, LedgerItem


def _ledger_to_domain(e: Ledger) -> LedgerEntry:
    return LedgerEntry(
        id=e.id,
        user_id=e.user_id,
        contra_user_id=e.contra_user_id,
        amount=Decimal(e.amount),
        type=EntryType.CREDIT if e.type.value == "credit" else EntryType.DEBIT,
        description=e.description or "",
    )


class SqlLedgerRepo:
    """
    Repository for ledger entries
    """

    def __init__(self, session: AsyncSession = Depends(get_async_session)):
        self.session = session

    # Create a ledger record
    async def add_ledger_entry(
        self, user_id: UUID, amount: Decimal, entry_type: EntryType
    ):
        entry = Ledger(
            user_id=user_id, contra_account_id=user_id, amount=amount, type=entry_type
        )
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def get_by_idempotency_key(self, idempotency_key: str):
        result = await self.session.execute(
            select(Ledger).where(Ledger.idempotency_key == idempotency_key)
        )
        return result.scalar_one_or_none()

    async def list_ledgers(
        self,
        limit: int = 50,
        offset: int = 0,
        entry_type: Optional[EntryTypeEnum] = None,
        user_id: Optional[UUID] = None,
        order_by: str = "created_at",
        order_dir: str = "desc",
    ) -> tuple[int, list[LedgerItem]]:
        # base query
        stmt = select(Ledger)

        # optional filters
        if entry_type:
            stmt = stmt.where(Ledger.type == entry_type)

        if user_id:
            # accept UUID or 32-char hex string (no dashes)
            if isinstance(user_id, str):
                user_id = UUID(user_id)
            stmt = stmt.where(Ledger.user_id == user_id)

        # ordering
        if order_by not in {"created_at", "amount"}:
            order_by = "created_at"
        col = getattr(Ledger, order_by)
        stmt = stmt.order_by(asc(col) if order_dir == "asc" else desc(col))

        # total count
        total_q = await self.session.execute(
            select(func.count()).select_from(stmt.subquery())
        )
        total = total_q.scalar() or 0

        # pagination and fetch
        stmt = stmt.limit(limit).offset(offset)
        result = await self.session.execute(stmt)
        records = result.scalars().all()

        # map ORM -> Pydantic
        items = [LedgerItem.from_orm(r) for r in records]

        return int(total), items


class SqlAccountRepo:
    """
    Repository for managing accounts
    """

    def __init__(self, session: AsyncSession = Depends(get_async_session)):
        self.session = session

    async def create(
        self,
        user_name: str,
        hashed_password: str,
        role: str,
        email: str = None,
        phone: str = None,
    ) -> Account:
        account = Account(
            user_name=user_name,
            hashed_password=hashed_password,
            email=email,
            phone=phone,
            role=role,
        )
        self.session.add(account)
        await self.session.flush()
        await self.session.refresh(account)
        return account

    async def get_by_user_id(self, user_id: UUID) -> Optional[Account]:
        result = await self.session.execute(
            select(Account).where(Account.user_id == user_id)
        )
        return result.scalar_one_or_none()

    # -------------------- Ledger Snapshot --------------------

    async def get_snapshot(self, user_id: UUID) -> Optional[AccountSnapshot]:
        result_acc = await self.session.execute(
            select(Account).where(Account.user_id == user_id)
        )
        acc_row = result_acc.scalars().first()
        if acc_row is None:
            return None

        # credit, debit, reserved sums
        result_credit = await self.session.execute(
            select(func.coalesce(func.sum(Ledger.amount), 0)).where(
                and_(Ledger.user_id == user_id, Ledger.type == EntryTypeEnum.credit)
            )
        )
        result_debit = await self.session.execute(
            select(func.coalesce(func.sum(Ledger.amount), 0)).where(
                and_(Ledger.user_id == user_id, Ledger.type == EntryTypeEnum.debit)
            )
        )
        result_reserved = await self.session.execute(
            select(func.coalesce(func.sum(Reservation.amount), 0)).where(
                and_(Reservation.user_id == user_id, Reservation.status == "reserved")
            )
        )
        credits = Decimal(result_credit.scalar() or 0)
        debits = Decimal(result_debit.scalar() or 0)
        reserved = Decimal(result_reserved.scalar() or 0)
        available = credits - debits - reserved

        return AccountSnapshot(user_id=user_id, available=available, locked=reserved)

    # Lock for Update
    async def lock_accounts_for_update(self, user_ids: List[UUID]) -> None:
        stmt = select(Account).where(Account.user_id.in_(user_ids)).with_for_update()
        await self.session.execute(stmt)

    # Reserve (Lock Funds)
    async def reserve_funds(self, user_id: UUID, amount: Decimal) -> bool:
        reservation = Reservation(user_id=user_id, amount=amount)
        self.session.add(reservation)
        await self.session.flush()
        return reservation

    # Release (Unlock Funds)
    async def release_funds(self, user_id: UUID, amount: Decimal) -> dict:
        # reserved sum
        result_sum = await self.session.execute(
            select(func.coalesce(func.sum(Reservation.amount), 0)).where(
                and_(Reservation.user_id == user_id, Reservation.status == "reserved")
            )
        )
        total_reserved_amount = Decimal(result_sum.scalar() or 0)
        if amount > total_reserved_amount:
            raise IncorrectValueError(
                f"amount is greater than reserved amount. reserved amount: {total_reserved_amount}"
            )
        # all reserved
        result = await self.session.execute(
            select(Reservation)
            .where(
                and_(Reservation.user_id == user_id, Reservation.status == "reserved")
            )
            .order_by(Reservation.created_at.asc())
        )

        reservations = result.scalars().all()
        remaining = amount
        released_amount = Decimal(0)

        for r in reservations:
            if remaining <= 0:
                break

            if r.amount <= remaining:
                remaining -= r.amount
                released_amount += r.amount
                r.status = "released"
            else:
                r.amount -= remaining
                released_amount += remaining
                remaining = Decimal(0)

        await self.session.flush()
        return {
            "released_amount": str(released_amount),
            "remaining_amount": str(remaining),
        }
