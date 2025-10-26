# src/ebcom/adapters/db/repo/auth_repo.py
from typing import Optional
from uuid import UUID

from pydantic import EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.ebcom.adapters.db.orm.orm_models import Account


class SqlAuthRepo:
    """
    Repository for Account
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        user_name: str,
        hashed_password: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        role: str = "user",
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

    async def get_by_user_name(self, user_name: str) -> Optional[Account]:
        q = select(Account).where(Account.user_name == user_name)
        res = await self.session.execute(q)
        return res.scalar_one_or_none()

    async def get_by_id(self, user_id: UUID) -> Optional[Account]:
        q = select(Account).where(Account.user_id == user_id)
        res = await self.session.execute(q)
        return res.scalar_one_or_none()

    async def get_by_email(self, email: EmailStr):
        stmt = select(Account).where(Account.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_phone(self, phone: str):
        stmt = select(Account).where(Account.phone == phone)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_password(self, account: Account, new_hashed: str) -> Account:
        account.hashed_password = new_hashed
        self.session.add(account)
        await self.session.flush()
        await self.session.refresh(account)
        return account
