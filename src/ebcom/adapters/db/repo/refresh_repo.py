# src/ebcom/adapters/db/refresh_repo.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from ..orm.orm_models import RefreshToken


class RefreshTokenRepo:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_id, jti, expires_at):
        rec = RefreshToken(user_id=user_id, jti=jti, expires_at=expires_at)
        self.session.add(rec)
        await self.session.flush()
        return rec

    async def get_by_jti(self, jti):
        q = await self.session.execute(
            select(RefreshToken).where(RefreshToken.jti == jti)
        )
        return q.scalar_one_or_none()

    async def revoke(self, jti):
        await self.session.execute(
            update(RefreshToken).where(RefreshToken.jti == jti).values(revoked=True)
        )
        await self.session.flush()

    async def revoke_user(self, user_id):
        await self.session.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id)
            .values(revoked=True)
        )
        await self.session.flush()
