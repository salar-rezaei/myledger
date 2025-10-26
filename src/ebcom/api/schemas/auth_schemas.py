from typing import Optional
from uuid import UUID
from enum import Enum
from pydantic import BaseModel, EmailStr, Field


class UserResponse(BaseModel):
    user_id: UUID
    user_name: str
    email: Optional[str] = None


class Role(str, Enum):
    ADMIN = "admin"
    USER = "user"


class RegisterRequest(BaseModel):
    user_name: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=6, max_length=20)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None


class RegisterResponse(BaseModel):
    user_id: str
    user_name: str


class LoginRequest(BaseModel):
    user_name: str
    password: str


class TokenResponse(BaseModel):
    access: str
    refresh: str
    expires_in: int
    user: UserResponse


class RefreshRequest(BaseModel):
    refresh_token: str
