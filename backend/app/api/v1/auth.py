"""Authentication, profile settings, and wallet balance endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.security import (
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import User
from app.schemas import (
    TokenResponse,
    UserLoginRequest,
    UserRead,
    UserRegisterRequest,
    UserUpdateRequest,
    WalletBalanceResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RefreshTokenRequest(BaseModel):
    """Refresh token payload for mobile clients (web uses HttpOnly cookie)."""

    refresh_token: str | None = None


def _attach_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        domain=settings.COOKIE_DOMAIN,
        path="/",
    )
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        domain=settings.COOKIE_DOMAIN,
        path="/",
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: UserRegisterRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> TokenResponse:
    """Create a new AstroAI user with 10 initial wallet credits."""
    conditions = []
    if payload.email:
        conditions.append(User.email == payload.email.lower())
    if payload.phone:
        conditions.append(User.phone == payload.phone.strip())

    existing = await db.execute(select(User).where(or_(*conditions)))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone already exists.",
        )

    user = User(
        email=payload.email.lower() if payload.email else None,
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        gender=payload.gender,
        preferred_language=payload.preferred_language,
        wallet_credits=10,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    settings = get_settings()
    access_token = create_access_token(user.id, user.preferred_language.value)
    refresh_token = create_refresh_token(user.id)
    _attach_auth_cookies(response, access_token, refresh_token)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserRead.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLoginRequest,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> TokenResponse:
    """Authenticate with email or phone and return JWT + HttpOnly cookies."""
    ident = payload.identifier.strip()
    stmt = select(User).where(
        or_(User.email == ident.lower(), User.phone == ident)
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    settings = get_settings()
    access_token = create_access_token(user.id, user.preferred_language.value)
    refresh_token = create_refresh_token(user.id)
    _attach_auth_cookies(response, access_token, refresh_token)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserRead.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db_session)],
    payload: RefreshTokenRequest | None = None,
) -> TokenResponse:
    """Issue a new access/refresh token pair from body token or HttpOnly cookie."""
    settings = get_settings()
    raw_refresh = (
        payload.refresh_token if payload and payload.refresh_token else None
    ) or request.cookies.get(settings.REFRESH_COOKIE_NAME)

    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing.",
        )

    try:
        decoded = decode_token(raw_refresh, expected_type="refresh")
        user_id = uuid.UUID(str(decoded["sub"]))
    except (TokenValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not active.",
        )

    access_token = create_access_token(user.id, user.preferred_language.value)
    new_refresh = create_refresh_token(user.id)
    _attach_auth_cookies(response, access_token, new_refresh)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserRead.model_validate(user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    """Clear HttpOnly authentication cookies for web clients."""
    settings = get_settings()
    response.delete_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        domain=settings.COOKIE_DOMAIN,
        path="/",
    )
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        domain=settings.COOKIE_DOMAIN,
        path="/",
    )


@router.get("/me", response_model=UserRead)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    """Return the authenticated user's profile and preferred language."""
    return UserRead.model_validate(current_user)


@router.patch("/me", response_model=UserRead)
async def update_me(
    payload: UserUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserRead:
    """Update user full name, gender, or bilingual language preference (`en`/`hi`)."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.gender is not None:
        current_user.gender = payload.gender
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language

    await db.commit()
    await db.refresh(current_user)
    return UserRead.model_validate(current_user)


@router.get("/wallet", response_model=WalletBalanceResponse)
async def get_wallet_balance(
    current_user: Annotated[User, Depends(get_current_user)],
) -> WalletBalanceResponse:
    """Fetch current credit balance."""
    return WalletBalanceResponse(
        user_id=current_user.id,
        wallet_credits=current_user.wallet_credits,
    )
