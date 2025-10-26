import pytest
from decimal import Decimal
from uuid import uuid4
from src.ebcom.adapters.db.repo.reconcilation_repo import SqlReconciliationRepository
from src.ebcom.adapters.db.orm.orm_models import (
    Account,
    Ledger,
    Reservation,
    EntryTypeEnum,
)
from src.ebcom.domain.exeptions import NotFound


class TestSqlReconciliationRepository:

    @pytest.mark.asyncio
    async def test_get_system_totals(self, db_session):
        # Arrange
        repo = SqlReconciliationRepository(db_session)
        user_id = uuid4()

        account = Account(
            user_id=user_id,
            user_name="test_user",
            hashed_password="hashed",
            email="test@test.com",
        )
        db_session.add(account)

        credit_entry = Ledger(
            user_id=user_id,
            contra_account_id=user_id,
            amount=Decimal("1000"),
            type=EntryTypeEnum.credit,
        )
        debit_entry = Ledger(
            user_id=user_id,
            contra_account_id=user_id,
            amount=Decimal("500"),
            type=EntryTypeEnum.debit,
        )
        db_session.add(credit_entry)
        db_session.add(debit_entry)

        reservation = Reservation(
            user_id=user_id, amount=Decimal("200"), status="reserved"
        )
        db_session.add(reservation)

        await db_session.commit()

        # Act
        result = await repo.get_system_totals()

        # Assert
        assert result["total_credit"] == Decimal("1000")
        assert result["total_debit"] == Decimal("500")
        assert result["total_reserved"] == Decimal("200")

    @pytest.mark.asyncio
    async def test_get_user_breakdown(self, db_session):
        # Arrange
        repo = SqlReconciliationRepository(db_session)
        user_id1 = uuid4()
        user_id2 = uuid4()

        account1 = Account(user_id=user_id1, user_name="user1", hashed_password="pwd1")
        account2 = Account(user_id=user_id2, user_name="user2", hashed_password="pwd2")
        db_session.add_all([account1, account2])

        ledger1 = Ledger(
            user_id=user_id1,
            contra_account_id=user_id1,
            amount=Decimal("1000"),
            type=EntryTypeEnum.credit,
        )
        ledger2 = Ledger(
            user_id=user_id1,
            contra_account_id=user_id1,
            amount=Decimal("300"),
            type=EntryTypeEnum.debit,
        )
        ledger3 = Ledger(
            user_id=user_id2,
            contra_account_id=user_id2,
            amount=Decimal("500"),
            type=EntryTypeEnum.credit,
        )
        db_session.add_all([ledger1, ledger2, ledger3])

        reservation = Reservation(
            user_id=user_id1, amount=Decimal("100"), status="reserved"
        )
        db_session.add(reservation)

        await db_session.commit()

        # Act
        result = await repo.get_user_breakdown()

        # Assert
        assert "totals" in result
        assert "user_breakdown" in result
        assert len(result["user_breakdown"]) == 2

        user1_data = result["user_breakdown"][str(user_id1)]
        assert user1_data["user_name"] == "user1"
        assert user1_data["total_credit"] == Decimal("1000")
        assert user1_data["total_debit"] == Decimal("300")
        assert user1_data["total_ledger_balance"] == Decimal("700")
        assert user1_data["total_reserved"] == Decimal("200")

    @pytest.mark.asyncio
    async def test_get_user_totals(self, db_session):
        # Arrange
        repo = SqlReconciliationRepository(db_session)
        user_id = uuid4()

        account = Account(
            user_id=user_id, user_name="test_user", hashed_password="hashed"
        )
        db_session.add(account)

        credit_entry = Ledger(
            user_id=user_id,
            contra_account_id=user_id,
            amount=Decimal("800"),
            type=EntryTypeEnum.credit,
        )
        debit_entry = Ledger(
            user_id=user_id,
            contra_account_id=user_id,
            amount=Decimal("300"),
            type=EntryTypeEnum.debit,
        )
        db_session.add_all([credit_entry, debit_entry])

        reservation = Reservation(
            user_id=user_id, amount=Decimal("150"), status="reserved"
        )
        db_session.add(reservation)

        await db_session.commit()

        # Act
        result = await repo.get_user_totals(user_id)

        # Assert
        assert result["user_name"] == "test_user"
        assert result["total_credit"] == Decimal("800")
        assert result["total_debit"] == Decimal("300")
        assert result["total_ledger_balance"] == Decimal("500")
        assert result["total_reserved"] == Decimal("150")
        assert "actual_available" in result

    @pytest.mark.asyncio
    async def test_get_user_totals_user_not_found(self, db_session):
        # Arrange
        repo = SqlReconciliationRepository(db_session)
        non_existent_user_id = uuid4()

        # Act & Assert
        with pytest.raises(NotFound, match="not found"):
            await repo.get_user_totals(non_existent_user_id)
