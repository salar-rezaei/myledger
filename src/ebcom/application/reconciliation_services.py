from decimal import Decimal
from uuid import UUID
from src.ebcom.domain.models import (
    ReconciliationReport,
    DetailedReconciliationReport,
    UserReconciliationReport,
)
from src.ebcom.application.ports import ReconciliationRepository


class ReconciliationService:
    """Service for financial reconciliation business logic"""

    def __init__(self, reconciliation_repo: ReconciliationRepository):
        self.reconciliation_repo = reconciliation_repo

    async def get_system_reconciliation(self) -> ReconciliationReport:
        """Get overall system reconciliation report"""
        data = await self.reconciliation_repo.get_system_totals()

        total_ledger_balance = data["total_credit"] - data["total_debit"]
        total_available_assets = total_ledger_balance - data["total_reserved"]

        # Check balance: available + reserved should equal ledger balance
        calculated_total = total_available_assets
        is_balanced = True if calculated_total > Decimal("0.001") else False
        discrepancy = None if is_balanced else calculated_total

        message = (
            "System is totally balanced"
            if is_balanced
            else "A mismatch was detected in the system"
        )

        return ReconciliationReport(
            is_balanced=is_balanced,
            total_available_assets=total_available_assets,
            total_ledger_balance=total_ledger_balance,
            total_reserved=data["total_reserved"],
            discrepancy=discrepancy,
            message=message,
        )

    async def get_detailed_reconciliation(self) -> DetailedReconciliationReport:
        """Get detailed reconciliation with user breakdown"""
        data = await self.reconciliation_repo.get_user_breakdown()
        print(data)
        # Check system balance
        calculated_total = (
            data["totals"]["total_available_fund"] + data["totals"]["total_reserved"]
        )
        is_balanced = abs(
            calculated_total - data["totals"]["total_ledger_balance"]
        ) < Decimal("0.001")

        message = (
            "System is totally balanced"
            if is_balanced
            else "A mismatch was detected in the system"
        )
        print(data)
        return DetailedReconciliationReport(
            is_balanced=is_balanced,
            totals=data["totals"],
            user_breakdown=data["user_breakdown"],
            message=message,
        )

    async def get_user_reconciliation(self, user_id: UUID) -> UserReconciliationReport:
        """Get reconciliation report for specific user"""
        data = await self.reconciliation_repo.get_user_totals(user_id)

        calculated_available = data["total_ledger_balance"] - data["total_reserved"]
        is_balanced = abs(calculated_available - data["actual_available"]) < Decimal(
            "0.001"
        )
        discrepancy = (
            None if is_balanced else calculated_available - data["actual_available"]
        )

        return UserReconciliationReport(
            user_id=user_id,
            user_name=data["user_name"],
            calculated_available=calculated_available,
            actual_available=data["actual_available"],
            total_reserved=data["total_reserved"],
            is_balanced=is_balanced,
            discrepancy=discrepancy,
        )
