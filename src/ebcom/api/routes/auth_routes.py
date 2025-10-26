# src/ebcom/api/routes/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.ebcom.api.api_helpers import get_auth_service
from src.ebcom.api.schemas.auth_schemas import *
from src.ebcom.db.session import get_async_session
from src.ebcom.application.auth_services import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


# -------------------- Admin Register --------------------


@router.post(
    "/admin/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_admin(
    payload: RegisterRequest,
    session: AsyncSession = Depends(get_async_session),
    svc: AuthService = Depends(get_auth_service),
):
    async with session.begin():
        user = await svc.register_user(
            payload.user_name,
            payload.password,
            role=Role.ADMIN,
            email=payload.email,
            phone=payload.phone,
        )

    return RegisterResponse(user_id=str(user.user_id), user_name=user.user_name)


# -------------------- User Register --------------------


@router.post(
    "/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED
)
async def register_user(
    payload: RegisterRequest,
    session: AsyncSession = Depends(get_async_session),
    svc: AuthService = Depends(get_auth_service),
):
    async with session.begin():
        user = await svc.register_user(
            payload.user_name,
            payload.password,
            role=Role.USER,
            email=payload.email,
            phone=payload.phone,
        )

    return RegisterResponse(user_id=str(user.user_id), user_name=user.user_name)


# -------------------- Login client --------------------


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_async_session),
    svc: AuthService = Depends(get_auth_service),
):

    async with session.begin():
        result = await svc.login(payload.user_name, payload.password)
    return TokenResponse(
        access=result.get("access"),
        refresh=result.get("refresh"),
        expires_in=result.get("expires_in"),
        user=result.get("user"),
    )


# -------------------- Get new refresh token --------------------


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    payload: RefreshRequest,
    session: AsyncSession = Depends(get_async_session),
    svc: AuthService = Depends(get_auth_service),
):
    try:
        async with session.begin():
            result = await svc.refresh(payload.refresh_token)
            return TokenResponse(
                access=result.get("access"),
                refresh=result.get("refresh"),
                expires_in=result.get("expires_in"),
                user=result.get("user"),
            )
    except Exception:
        raise HTTPException(status_code=401, detail="invalid or expired token")
