"""Authentication, profile settings, and wallet balance endpoints."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel
from redis.asyncio import Redis
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.redis_client import check_rate_limit, get_redis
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
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserLoginRequest,
    UserRead,
    UserRegisterRequest,
    UserUpdateRequest,
    WalletBalanceResponse,
)
from app.services.email_service import (
    EmailDeliveryError,
    EmailNotConfiguredError,
    EmailService,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RefreshTokenRequest(BaseModel):
    """Refresh token payload for mobile clients (web uses HttpOnly cookie)."""

    refresh_token: str | None = None


def _normalize_phone(phone: str) -> str:
    """Strip spaces, hyphens, and parentheses from phone strings."""
    return re.sub(r"[\s\-()]+", "", phone.strip())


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
    normalized_email = payload.email.strip().lower() if payload.email else None
    normalized_phone = _normalize_phone(payload.phone) if payload.phone else None

    conditions = []
    if normalized_email:
        conditions.append(User.email == normalized_email)
    if normalized_phone:
        conditions.append(User.phone == normalized_phone)

    existing = await db.execute(select(User).where(or_(*conditions)))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone already exists.",
        )

    user = User(
        email=normalized_email,
        phone=normalized_phone,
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
    ident_phone = _normalize_phone(ident)
    stmt = select(User).where(
        or_(User.email == ident.lower(), User.phone == ident_phone)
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


def _hash_reset_code(user_id: uuid.UUID, code: str) -> str:
    settings = get_settings()
    msg = f"{user_id}:{code}".encode("utf-8")
    return hmac.new(
        settings.JWT_SECRET_KEY.encode("utf-8"),
        msg,
        hashlib.sha256,
    ).hexdigest()


async def _find_user_by_identifier(db: AsyncSession, identifier: str) -> User | None:
    ident = identifier.strip()
    ident_phone = _normalize_phone(ident)
    stmt = select(User).where(
        or_(User.email == ident.lower(), User.phone == ident_phone)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ForgotPasswordResponse:
    """Generate a time-limited 6-digit reset OTP in Redis and email it via SMTP."""
    settings = get_settings()
    email_service = EmailService(settings)
    if not email_service.is_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Password reset email delivery is not configured yet. Set SMTP_HOST, "
                "SMTP_PORT, SMTP_USER, and SMTP_PASSWORD in backend/.env."
            ),
        )

    ident_key = payload.identifier.strip().lower()
    allowed = await check_rate_limit(
        f"astroai:rl:pwreset:{ident_key}",
        max_requests=5,
        window_seconds=900,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset attempts. Please try again in 15 minutes.",
        )

    user = await _find_user_by_identifier(db, payload.identifier)
    generic_msg = (
        "If an account with an email address matches that identifier, "
        "a 6-digit password reset code has been sent (valid for 10 minutes)."
    )
    if user is None or not user.is_active or not user.email:
        return ForgotPasswordResponse(message=generic_msg)

    code = f"{secrets.randbelow(900000) + 100000}"
    record = json.dumps({"code_hash": _hash_reset_code(user.id, code), "attempts": 0})
    redis_key = f"astroai:pwreset:{user.id}"

    client = get_redis()
    ephemeral: Redis | None = None
    try:
        if client is None:
            ephemeral = Redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)
            client = ephemeral
        await client.setex(redis_key, settings.PASSWORD_RESET_CODE_TTL_SECONDS, record)
    finally:
        if ephemeral is not None:
            await ephemeral.aclose()

    try:
        await email_service.send_password_reset_code(
            to_email=user.email,
            full_name=user.full_name,
            code=code,
            ttl_minutes=max(1, settings.PASSWORD_RESET_CODE_TTL_SECONDS // 60),
        )
    except (EmailNotConfiguredError, EmailDeliveryError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return ForgotPasswordResponse(message=generic_msg)


@router.post("/reset-password", response_model=ForgotPasswordResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ForgotPasswordResponse:
    """Verify the 6-digit Redis OTP and update the user's password."""
    user = await _find_user_by_identifier(db, payload.identifier)
    invalid_exc = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid or expired password reset code.",
    )
    if user is None or not user.is_active:
        raise invalid_exc

    settings = get_settings()
    redis_key = f"astroai:pwreset:{user.id}"
    client = get_redis()
    ephemeral: Redis | None = None
    try:
        if client is None:
            ephemeral = Redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)
            client = ephemeral

        raw_record = await client.get(redis_key)
        if not raw_record:
            raise invalid_exc

        data = json.loads(raw_record)
        attempts = int(data.get("attempts", 0))
        if attempts >= 5:
            await client.delete(redis_key)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum verification attempts exceeded. Request a new reset code.",
            )

        expected_hash = str(data.get("code_hash", ""))
        provided_hash = _hash_reset_code(user.id, payload.code.strip())
        if not hmac.compare_digest(expected_hash, provided_hash):
            attempts += 1
            if attempts >= 5:
                await client.delete(redis_key)
            else:
                ttl = max(60, int(await client.ttl(redis_key) or 60))
                await client.setex(
                    redis_key,
                    ttl,
                    json.dumps({"code_hash": expected_hash, "attempts": attempts}),
                )
            raise invalid_exc

        user.password_hash = hash_password(payload.new_password)
        await db.commit()
        await client.delete(redis_key)
    finally:
        if ephemeral is not None:
            await ephemeral.aclose()

    return ForgotPasswordResponse(
        message="Password reset successfully. You can now sign in with your new password."
    )


@router.post("/change-password", response_model=ForgotPasswordResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ForgotPasswordResponse:
    """Update password for the currently signed-in user."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect.",
        )
    current_user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return ForgotPasswordResponse(message="Password updated successfully.")
