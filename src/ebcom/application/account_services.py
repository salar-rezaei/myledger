# src/ebcom/application/account_services.py
from decimal import Decimal
from uuid import UUID
from fastapi import HTTPException

from src.ebcom.adapters.cache.hybrid_idempotency_repo import HybridIdempotencyRepo
from src.ebcom.domain.models import EntryType
from src.ebcom.domain.exeptions import InsufficientFundsError, IncorrectValueError
from src.ebcom.adapters.db.repo.services_repo import SqlLedgerRepo, SqlAccountRepo
from src.ebcom.adapters.cache.sql_idempotency_repo import SqlIdempotencyRepo


class AccountService:
    """
    Logic for Account
    """

    def __init__(
        self,
        account_repo: SqlAccountRepo,
        ledger_repo: SqlLedgerRepo,
        idem_repo: HybridIdempotencyRepo,
    ):
        self.account_repo = account_repo
        self.ledger_repo = ledger_repo
        self.idem_repo = idem_repo

    # -------------------- Idempotency helpers --------------------

    async def _ensure_idempotency(self, idempotency_key: str):
        if not idempotency_key:
            raise HTTPException(
                status_code=400, detail="Idempotency-Key header required"
            )
        record = await self.idem_repo.get(idempotency_key)
        return record

    async def _save_idempotency_result(
        self, idempotency_key: str, payload: dict, in_tx: bool = False
    ):
        print(in_tx)
        if in_tx:
            await self.idem_repo.set_in_tx(
                self.idem_repo.session, idempotency_key, payload
            )
        else:
            await self.idem_repo.create(idempotency_key, payload)

    # -------------------- Deposit --------------------

    async def deposit(self, user_id: UUID, amount: Decimal, idempotency_key: str):
        existing = await self._ensure_idempotency(idempotency_key)
        if existing:
            return existing

        snapshot = await self.account_repo.get_snapshot(user_id)
        if snapshot is None:
            raise HTTPException(status_code=404, detail="account not found")

        entry = await self.ledger_repo.add_ledger_entry(
            user_id=user_id, amount=amount, entry_type=EntryType.CREDIT
        )

        result_payload = {"entry_id": str(entry.id), "status": "ok"}
        await self._save_idempotency_result(idempotency_key, result_payload)
        return result_payload

    # -------------------- Withdraw --------------------

    async def withdraw(self, user_id: UUID, amount: Decimal, idempotency_key: str):
        existing = await self._ensure_idempotency(idempotency_key)
        if existing:
            return existing

        snapshot = await self.account_repo.get_snapshot(user_id)
        if snapshot is None:
            raise HTTPException(status_code=404, detail="account not found")

        if Decimal(snapshot.available) < Decimal(amount):
            raise InsufficientFundsError("insufficient funds")

        entry = await self.ledger_repo.add_ledger_entry(
            user_id=user_id, amount=amount, entry_type=EntryType.DEBIT
        )

        result_payload = {"entry_id": str(entry.id), "status": "ok"}
        await self._save_idempotency_result(idempotency_key, result_payload)
        return result_payload

    # -------------------- Transfer --------------------

    async def transfer(
        self,
        from_account: UUID,
        to_account: UUID,
        amount: Decimal,
        idempotency_key: str,
    ):
        existing = await self._ensure_idempotency(idempotency_key)
        if existing:
            return existing
        if from_account == to_account:
            raise IncorrectValueError("Destination can not be the same as the origin")
        # lock both accounts to avoid race conditions
        ids_sorted = sorted([str(from_account), str(to_account)])
        ids_sorted_uuid = [UUID(i) for i in ids_sorted]
        await self.account_repo.lock_accounts_for_update(user_ids=ids_sorted_uuid)

        from_snap = await self.account_repo.get_snapshot(from_account)
        to_snap = await self.account_repo.get_snapshot(to_account)

        if not from_snap or not to_snap:
            raise HTTPException(status_code=404, detail="account not found")
        if Decimal(from_snap.available) < Decimal(amount):
            raise InsufficientFundsError("insufficient funds for transfer")

        debit_entry = await self.ledger_repo.add_ledger_entry(
            user_id=from_account, amount=amount, entry_type=EntryType.DEBIT
        )

        credit_entry = await self.ledger_repo.add_ledger_entry(
            user_id=to_account, amount=amount, entry_type=EntryType.CREDIT
        )

        result_payload = {
            "debit_entry_id": str(debit_entry.id),
            "credit_entry_id": str(credit_entry.id),
            "status": "ok",
        }
        await self._save_idempotency_result(idempotency_key, result_payload)
        return result_payload

    # -------------------- Reserve Funds --------------------

    async def reserve(self, user_id: UUID, amount: Decimal, idempotency_key: str):

        existing = await self._ensure_idempotency(idempotency_key)

        if existing:
            return existing
        snapshot = await self.account_repo.get_snapshot(user_id)
        if not snapshot or snapshot.available < amount:
            raise InsufficientFundsError("not enough balance to reserve")

        reservation = await self.account_repo.reserve_funds(user_id, amount)
        result_payload = {"reservation_id": str(reservation.id), "status": "reserved"}
        await self._save_idempotency_result(idempotency_key, result_payload)
        return result_payload

    # -------------------- Release Funds --------------------

    async def release(self, user_id: UUID, amount: Decimal, idempotency_key: str):

        existing = await self._ensure_idempotency(idempotency_key)
        if existing:
            return existing

        result_payload = await self.account_repo.release_funds(user_id, amount)
        # result_payload = {"amount": amount, "status": "released"}
        await self._save_idempotency_result(idempotency_key, result_payload)
        return result_payload
