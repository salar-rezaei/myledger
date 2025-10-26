import pytest
from decimal import Decimal
from uuid import uuid4, UUID
from unittest.mock import AsyncMock, Mock
from src.ebcom.application.reconciliation_services import ReconciliationService
from src.ebcom.domain.models import ReconciliationReport, DetailedReconciliationReport
from src.ebcom.application.ports import ReconciliationRepository


class TestReconciliationService:

    @pytest.fixture
    def mock_repo(self):
        return AsyncMock(spec=ReconciliationRepository)

    @pytest.fixture
    def service(self, mock_repo):
        return ReconciliationService(mock_repo)

    @pytest.mark.asyncio
    async def test_get_system_reconciliation_balanced(self, service, mock_repo):
        # Arrange
        mock_repo.get_system_totals.return_value = {
            "total_credit": Decimal("3000"),
            "total_debit": Decimal("1000"),
            "total_reserved": Decimal("500"),
        }

        # Act
        result = await service.get_system_reconciliation()

        # Assert
        assert result.is_balanced == True
        assert result.total_ledger_balance == Decimal("2000")
        assert result.total_available_assets == Decimal("1500")
        assert result.total_reserved == Decimal("500")
        assert result.discrepancy is None
        assert "totally balanced" in result.message
        mock_repo.get_system_totals.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_system_reconciliation_unbalanced(self, service, mock_repo):
        # Arrange
        mock_repo.get_system_totals.return_value = {
            "total_credit": Decimal("3000"),
            "total_debit": Decimal("1000"),
            "total_reserved": Decimal("2100"),
        }

        # Act
        result = await service.get_system_reconciliation()

        # Assert
        assert result.is_balanced == False
        assert result.total_ledger_balance == Decimal("2000")
        assert result.total_available_assets == Decimal("-100")
        assert result.discrepancy == Decimal("-100")
        assert "mismatch was" in result.message

    @pytest.mark.asyncio
    async def test_get_detailed_reconciliation(self, service, mock_repo):
        # Arrange
        mock_repo.get_user_breakdown.return_value = {
            "totals": {
                "total_credit": Decimal("3000"),
                "total_debit": Decimal("1000"),
                "total_ledger_balance": Decimal("2000"),
                "total_reserved": Decimal("500"),
                "total_available_assets": Decimal("1500"),
            },
            "user_breakdown": {
                "user1": {
                    "user_name": "test_user",
                    "total_credit": Decimal("1000"),
                    "total_debit": Decimal("500"),
                    "total_ledger_balance": Decimal("500"),
                    "total_reserved": Decimal("100"),
                    "calculated_available": Decimal("400"),
                }
            },
        }

        # Act
        result = await service.get_detailed_reconciliation()

        # Assert
        assert isinstance(result, DetailedReconciliationReport)
        assert result.totals["total_credit"] == Decimal("3000")
        assert "user1" in result.user_breakdown
        mock_repo.get_user_breakdown.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_user_reconciliation_balanced(self, service, mock_repo):
        # Arrange
        user_id = uuid4()
        mock_repo.get_user_totals.return_value = {
            "user_name": "test_user",
            "total_credit": Decimal("1000"),
            "total_debit": Decimal("500"),
            "total_ledger_balance": Decimal("500"),
            "total_reserved": Decimal("100"),
            "actual_available": Decimal("400"),
        }

        # Act
        result = await service.get_user_reconciliation(user_id)

        # Assert
        assert result.is_balanced == True
        assert result.user_id == user_id
        assert result.calculated_available == Decimal("400")
        assert result.actual_available == Decimal("400")
        assert result.discrepancy is None

    @pytest.mark.asyncio
    async def test_get_user_reconciliation_unbalanced(self, service, mock_repo):
        # Arrange
        user_id = uuid4()
        mock_repo.get_user_totals.return_value = {
            "user_name": "test_user",
            "total_credit": Decimal("1000"),
            "total_debit": Decimal("500"),
            "total_ledger_balance": Decimal("500"),
            "total_reserved": Decimal("100"),
            "actual_available": Decimal("350"),
        }

        # Act
        result = await service.get_user_reconciliation(user_id)

        # Assert
        assert result.is_balanced == False
        assert result.discrepancy == Decimal("50")
