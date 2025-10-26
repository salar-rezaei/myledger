# src/ebcom/adapters/db/orm_models.py
from sqlalchemy.orm import declarative_base
from sqlalchemy import (
    Column,
    DateTime,
    String,
    Numeric,
    Enum,
    func,
    ForeignKey,
    JSON,
    text,
    Boolean,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
import enum
from uuid import uuid4


Base = declarative_base()


class EntryTypeEnum(str, enum.Enum):
    debit = "debit"
    credit = "credit"


class Account(Base):
    __tablename__ = "accounts"

    id = Column(PGUUID(as_uuid=True), default=uuid4, unique=True)
    user_id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    email = Column(String, unique=True, index=True)
    phone = Column(String, unique=True, index=True)
    role = Column(String, default="user")
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # ledgers = relationship("Ledger", back_populates="account")


class Ledger(Base):
    __tablename__ = "ledger"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(
        PGUUID(as_uuid=True), ForeignKey("accounts.user_id"), nullable=False, index=True
    )
    contra_account_id = Column(PGUUID(as_uuid=True), nullable=False)
    amount = Column(Numeric(18, 6), nullable=False)
    type = Column(Enum(EntryTypeEnum), nullable=False)
    description = Column(String, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(
        PGUUID(as_uuid=True), ForeignKey("accounts.user_id"), nullable=False, index=True
    )
    amount = Column(Numeric(18, 6), nullable=False)
    reason = Column(String, nullable=True)
    status = Column(String, nullable=False, default="reserved")
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Idempotency(Base):
    __tablename__ = "idempotency"

    key = Column(String, primary_key=True)
    result = Column(JSON, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(
        PGUUID(as_uuid=True),
        ForeignKey("accounts.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    jti = Column(String, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
