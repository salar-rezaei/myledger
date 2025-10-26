from decimal import Decimal
from uuid import UUID
from typing import Dict, Any
from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from src.ebcom.adapters.db.orm.orm_models import (
    Account,
    Ledger,
    Reservation,
    EntryTypeEnum,
)
from src.ebcom.application.ports import ReconciliationRepository
from src.ebcom.adapters.db.repo.services_repo import SqlAccountRepo
from src.ebcom.domain.exeptions import NotFound


class SqlReconciliationRepository(ReconciliationRepository):
    """SQL implementation of reconciliation repository"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_system_totals(self) -> Dict[str, Any]:
        """Get system-wide totals"""
        # Total credit
        credit_sum = await self.session.scalar(
            select(func.coalesce(func.sum(Ledger.amount), 0)).where(
                Ledger.type == EntryTypeEnum.credit
            )
        ) or Decimal("0")

        # Total debit
        debit_sum = await self.session.scalar(
            select(func.coalesce(func.sum(Ledger.amount), 0)).where(
                Ledger.type == EntryTypeEnum.debit
            )
        ) or Decimal("0")

        # Total reserved
        reserved_sum = await self.session.scalar(
            select(func.coalesce(func.sum(Reservation.amount), 0)).where(
                Reservation.status == "reserved"
            )
        ) or Decimal("0")

        return {
            "total_credit": credit_sum,
            "total_debit": debit_sum,
            "total_reserved": reserved_sum,
        }

    async def get_user_breakdown(self) -> Dict[str, Any]:
        """Get user-level breakdown with totals"""
        # User-level breakdown query
        user_breakdown_query = (
            select(
                Account.user_id,
                Account.user_name,
                func.coalesce(
                    func.sum(
                        case(
                            (Ledger.type == EntryTypeEnum.credit, Ledger.amount),
                            else_=0,
                        )
                    ),
                    0,
                ).label("total_credit"),
                func.coalesce(
                    func.sum(
                        case(
                            (Ledger.type == EntryTypeEnum.debit, Ledger.amount), else_=0
                        )
                    ),
                    0,
                ).label("total_debit"),
                func.coalesce(
                    func.sum(
                        case(
                            (Reservation.status == "reserved", Reservation.amount),
                            else_=0,
                        )
                    ),
                    0,
                ).label("total_reserved"),
            )
            .select_from(Account)
            .outerjoin(Ledger, Account.user_id == Ledger.user_id)
            .outerjoin(Reservation, Account.user_id == Reservation.user_id)
            .group_by(Account.user_id, Account.user_name)
        )

        result = await self.session.execute(user_breakdown_query)
        user_rows = result.all()

        # Calculate totals
        total_credit = Decimal("0")
        total_debit = Decimal("0")
        total_reserved = Decimal("0")
        user_details = {}

        for row in user_rows:
            user_credit = row.total_credit or Decimal("0")
            user_debit = row.total_debit or Decimal("0")
            user_reserved = row.total_reserved or Decimal("0")

            user_ledger_balance = user_credit - user_debit
            user_available = user_ledger_balance - user_reserved

            total_credit += user_credit
            total_debit += user_debit
            total_reserved += user_reserved

            user_details[str(row.user_id)] = {
                "user_name": row.user_name,
                "total_credit": user_credit,
                "total_debit": user_debit,
                "total_ledger_balance": user_ledger_balance,
                "total_reserved": user_reserved,
                "available_fund": user_available,
            }

        total_ledger_balance = total_credit - total_debit
        total_available_assets = total_ledger_balance - total_reserved

        return {
            "totals": {
                "total_credit": total_credit,
                "total_debit": total_debit,
                "total_ledger_balance": total_ledger_balance,
                "total_reserved": total_reserved,
                "total_available_fund": total_available_assets,
            },
            "user_breakdown": user_details,
        }

    async def get_user_totals(self, user_id: UUID) -> Dict[str, Any]:
        """Get totals for specific user"""
        # Get user account
        user_account = await self.session.scalar(
            select(Account).where(Account.user_id == user_id)
        )
        if not user_account:
            raise NotFound("user not found")
        # User credit and debit
        credit_sum = await self.session.scalar(
            select(func.coalesce(func.sum(Ledger.amount), 0)).where(
                Ledger.user_id == user_id, Ledger.type == EntryTypeEnum.credit
            )
        ) or Decimal("0")

        debit_sum = await self.session.scalar(
            select(func.coalesce(func.sum(Ledger.amount), 0)).where(
                Ledger.user_id == user_id, Ledger.type == EntryTypeEnum.debit
            )
        ) or Decimal("0")

        # User reserved
        reserved_sum = await self.session.scalar(
            select(func.coalesce(func.sum(Reservation.amount), 0)).where(
                Reservation.user_id == user_id, Reservation.status == "reserved"
            )
        ) or Decimal("0")

        # Get actual available from account snapshot
        account_repo = SqlAccountRepo(self.session)
        snapshot = await account_repo.get_snapshot(user_id)
        actual_available = snapshot.available if snapshot else Decimal("0")

        total_ledger_balance = credit_sum - debit_sum

        return {
            "user_name": user_account.user_name,
            "total_credit": credit_sum,
            "total_debit": debit_sum,
            "total_ledger_balance": total_ledger_balance,
            "total_reserved": reserved_sum,
            "actual_available": actual_available,
        }
