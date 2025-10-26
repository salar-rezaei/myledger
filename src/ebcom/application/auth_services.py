# src/ebcom/application/auth_service.py
from passlib.context import CryptContext
from uuid import uuid4, UUID
from datetime import datetime, timedelta
from fastapi import HTTPException

from src.ebcom.adapters.db.repo.auth_repo import SqlAuthRepo
from src.ebcom.adapters.db.repo.refresh_repo import RefreshTokenRepo
from src.ebcom.adapters.db.repo.services_repo import SqlAccountRepo
from src.ebcom.core.token import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from src.ebcom.core.config import settings

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(
        self,
        account_repo: SqlAccountRepo,
        auth_repo: SqlAuthRepo,
        refresh_repo: RefreshTokenRepo,
    ):
        self.account_repo = account_repo
        self.auth_repo = auth_repo
        self.refresh_repo = refresh_repo

    async def register_user(self, user_name, password, role, email=None, phone=None):
        hashed = hash_password(password)
        # check username, email, phone number existence
        if await self.auth_repo.get_by_user_name(user_name):
            raise HTTPException(status_code=400, detail="username already exists")
        if email and await self.auth_repo.get_by_email(email):
            raise HTTPException(status_code=400, detail="Email already registered")
        if phone and await self.auth_repo.get_by_phone(phone):
            raise HTTPException(
                status_code=400, detail="Phone number already registered"
            )
        user = await self.account_repo.create(
            user_name, hashed, role=role, email=email, phone=phone
        )
        return user

    async def login(self, user_name, password):
        user = await self.auth_repo.get_by_user_name(user_name)
        if not user:
            raise HTTPException(status_code=401, detail="invalid username")
        if not verify_password(password, user.hashed_password):
            raise HTTPException(status_code=401, detail="invalid password")

        subject = str(user.user_id)
        # create refresh jti and store
        jti = str(uuid4())
        expires_at = datetime.now() + timedelta(
            minutes=settings.refresh_token_expire_minutes
        )
        await self.refresh_repo.create(
            user_id=user.user_id, jti=jti, expires_at=expires_at
        )

        access = create_access_token(subject)
        refresh = create_refresh_token(subject, jti)
        return {
            "access": access,
            "refresh": refresh,
            "expires_in": settings.access_token_expire_minutes * 60,
            "user": dict(
                user_id=user.user_id, user_name=user.user_name, email=user.email
            ),
        }

    async def refresh(self, refresh_token_payload):
        refresh_token = decode_token(refresh_token_payload)
        if refresh_token.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="invalid token type")
        user_id = refresh_token.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="invalid token payload")
        user = await self.auth_repo.get_by_id(UUID(user_id))
        if not user:
            raise HTTPException(status_code=401, detail="user not found")
        # payload from decode_token
        jti = refresh_token.get("jti")
        sub = refresh_token.get("sub")
        rec = await self.refresh_repo.get_by_jti(jti)
        if not rec or rec.revoked:
            raise HTTPException(status_code=401, detail="invalid or expired token")
        # Rotate refresh token, revoke old and create new
        await self.refresh_repo.revoke(jti)
        new_jti = str(uuid4())
        expires_at = datetime.now() + timedelta(
            minutes=settings.refresh_token_expire_minutes
        )
        await self.refresh_repo.create(
            user_id=rec.user_id, jti=new_jti, expires_at=expires_at
        )
        access = create_access_token(sub)
        new_refresh = create_refresh_token(sub, new_jti)
        return {
            "access": access,
            "refresh": new_refresh,
            "expires_in": settings.access_token_expire_minutes * 60,
            "user": dict(
                user_id=user.user_id, user_name=user.user_name, email=user.email
            ),
        }
