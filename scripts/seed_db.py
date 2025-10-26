# src/ebcom/scripts/seed_db.py
import asyncio
from uuid import uuid4
from decimal import Decimal

from sqlalchemy import select

from src.ebcom.db.session import AsyncSessionLocal
from src.ebcom.adapters.db.orm.orm_models import Account, Ledger, EntryTypeEnum
from src.ebcom.core.token import hash_password
from src.ebcom.core.logging import logger


async def seed_db():
    async with AsyncSessionLocal() as session:
        async with session.begin():
            existing_admin = await session.execute(
                select(Account).where(Account.user_name == "admin")
            )
            if existing_admin.scalars().first():
                logger.info("Database already seeded, skipping.")
                return

            logger.info("Seeding database with initial data...")

            admin = Account(
                user_id=uuid4(),
                user_name="admin",
                hashed_password=hash_password("admin123"),
                email="admin@example.com",
                phone="0911222222222",
                role="admin",
            )

            user1 = Account(
                user_id=uuid4(),
                user_name="alice",
                hashed_password=hash_password("user123"),
                email="alice@example.com",
                phone="0935123456789",
                role="user",
            )

            user2 = Account(
                user_id=uuid4(),
                user_name="bob",
                hashed_password=hash_password("user123"),
                email="bob@example.com",
                phone="0912111111111",
                role="user",
            )

            session.add_all([admin, user1, user2])
            await session.flush()

            txns = [
                Ledger(
                    user_id=user1.user_id,
                    contra_account_id=user1.id,
                    amount=Decimal(50),
                    type=EntryTypeEnum.credit,
                    description="Initial deposit for alice",
                ),
                Ledger(
                    user_id=user2.user_id,
                    contra_account_id=user2.id,
                    amount=Decimal(200),
                    type=EntryTypeEnum.credit,
                    description="Initial deposit for bob",
                ),
            ]
            session.add_all(txns)

            await session.commit()
            logger.info("Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed_db())
