# src/ebcom/application/ledger_service.py
from typing import Optional
from uuid import UUID
from src.ebcom.domain.models import LedgerListResponse, EntryType
from src.ebcom.adapters.db.repo.services_repo import SqlLedgerRepo, SqlAccountRepo


class LedgerService:
    def __init__(self, account_repo: SqlAccountRepo, ledger_repo: SqlLedgerRepo):
        self.account_repo = account_repo
        self.ledger_repo = ledger_repo

    async def list_ledgers(
        self,
        limit: int = 50,
        offset: int = 0,
        type: Optional[str] = None,
        user_id: Optional[UUID] = None,
        order_by: str = "created_at",
        order_dir: str = "desc",
    ) -> LedgerListResponse:
        entry_type = None
        if type:
            entry_type = EntryType(type.lower())
        total, items = await self.ledger_repo.list_ledgers(
            limit, offset, entry_type, user_id, order_by, order_dir
        )
        return LedgerListResponse(total=total, limit=limit, offset=offset, items=items)
