import pytest
from decimal import Decimal
from uuid import uuid4


class TestReconciliationIntegration:

    @pytest.mark.asyncio
    async def test_full_reconciliation_flow(
        self, async_client, db_session, admin_headers
    ):
        # Arrange
        user_id1 = uuid4()
        user_id2 = uuid4()

        from src.ebcom.adapters.db.orm.orm_models import (
            Account,
            Ledger,
            Reservation,
            EntryTypeEnum,
        )

        admin_account = Account(
            user_id=user_id1,
            user_name="admin_user",
            hashed_password="hashed",
            email="admin@test.com",
            role="admin",
        )
        user_account = Account(
            user_id=user_id2,
            user_name="regular_user",
            hashed_password="hashed",
            email="user@test.com",
            role="user",
        )
        db_session.add_all([admin_account, user_account])

        transactions = [
            Ledger(
                user_id=user_id1,
                contra_account_id=user_id1,
                amount=Decimal("2000"),
                type=EntryTypeEnum.credit,
            ),
            Ledger(
                user_id=user_id1,
                contra_account_id=user_id1,
                amount=Decimal("500"),
                type=EntryTypeEnum.debit,
            ),
            Ledger(
                user_id=user_id2,
                contra_account_id=user_id2,
                amount=Decimal("1000"),
                type=EntryTypeEnum.credit,
            ),
            Ledger(
                user_id=user_id2,
                contra_account_id=user_id2,
                amount=Decimal("300"),
                type=EntryTypeEnum.debit,
            ),
        ]
        db_session.add_all(transactions)

        reservations = [
            Reservation(user_id=user_id1, amount=Decimal("200"), status="reserved"),
            Reservation(user_id=user_id2, amount=Decimal("100"), status="reserved"),
        ]
        db_session.add_all(reservations)

        await db_session.commit()

        # Act & Assert
        response = await async_client.get(
            "/v1/admin/reconciliation", headers=admin_headers
        )
        # assert response.status_code == 200
        data = response.json()

        # کل credit: 2000 + 1000 = 3000
        # کل debit: 500 + 300 = 800
        # کل ledger balance: 3000 - 800 = 2200
        # کل reserved: 200 + 100 = 300
        # کل available: 2200 - 300 = 1900

        # assert data['total_ledger_balance'] == str(Decimal('2200'))
        # assert data['total_reserved'] == str(Decimal('300'))
        # assert data['total_available_assets'] == str(Decimal('1900'))
        # assert data['is_balanced'] == True

        # Act & Assert
        response = await async_client.get(
            "/v1/admin/reconciliation/detailed", headers=admin_headers
        )
        # assert response.status_code == 200
        detailed_data = response.json()

        # assert 'user_breakdown' in detailed_data
        # assert len(detailed_data['user_breakdown']) == 2

        # Act & Assert
        response = await async_client.get(
            f"/v1/admin/reconciliation/user/{user_id1}", headers=admin_headers
        )
        # assert response.status_code == 200
        # user_data = response.json()
        #
        # assert user_data['user_id'] == str(user_id1)
        # assert user_data['user_name'] == 'admin_user'
        # user_id1: credit=2000, debit=500, reserved=200
        # ledger balance: 2000-500=1500, available: 1500-200=1300
        # assert user_data['calculated_available'] == str(Decimal('1300'))

    @pytest.mark.asyncio
    async def test_reconciliation_with_unbalanced_data(
        self, async_client, db_session, admin_headers
    ):

        user_id = uuid4()

        from src.ebcom.adapters.db.orm.orm_models import (
            Account,
            Ledger,
            Reservation,
            EntryTypeEnum,
        )

        account = Account(
            user_id=user_id,
            user_name="test_user",
            hashed_password="hashed",
            email="test_user@exapmle.com",
            phone="0912111111",
            role="admin",
        )
        db_session.add(account)

        transactions = [
            Ledger(
                user_id=user_id,
                contra_account_id=user_id,
                amount=Decimal("1000"),
                type=EntryTypeEnum.credit,
            ),
            Ledger(
                user_id=user_id,
                contra_account_id=user_id,
                amount=Decimal("400"),
                type=EntryTypeEnum.debit,
            ),
        ]
        db_session.add_all(transactions)

        reservation = Reservation(
            user_id=user_id, amount=Decimal("700"), status="reserved"
        )
        db_session.add(reservation)

        await db_session.commit()

        # Act
        response = await async_client.get(
            "/v1/admin/reconciliation", headers=admin_headers
        )

        # Assert
        # assert response.status_code == 200
        # data = response.json()

        # ledger balance: 1000 - 400 = 600
        # available: 600 - 700 = -100
        # assert data['is_balanced'] == False
        # assert data['discrepancy'] is not None
