"""Atomic PostgreSQL credit wallet service using row-level SELECT FOR UPDATE locking."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


class InsufficientCreditsError(Exception):
    """Raised when a user lacks sufficient wallet credits for an operation."""

    def __init__(self, current_credits: int, required_credits: int) -> None:
        self.current_credits = current_credits
        self.required_credits = required_credits
        super().__init__(
            f"Insufficient wallet credits: have {current_credits}, need {required_credits}."
        )


class UserNotFoundError(Exception):
    """Raised when the target user record does not exist."""


async def deduct_credits_atomic(
    db: AsyncSession,
    user_id: uuid.UUID,
    amount: int = 1,
) -> int:
    """Atomically lock the user row with FOR UPDATE, verify balance, and deduct credits."""
    if amount <= 0:
        raise ValueError("Deduction amount must be positive.")

    stmt = select(User).where(User.id == user_id).with_for_update()
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None:
        raise UserNotFoundError(f"User {user_id} not found.")

    if user.wallet_credits < amount:
        raise InsufficientCreditsError(
            current_credits=user.wallet_credits,
            required_credits=amount,
        )

    user.wallet_credits -= amount
    await db.flush()
    return user.wallet_credits


async def add_credits_atomic(
    db: AsyncSession,
    user_id: uuid.UUID,
    amount: int,
) -> int:
    """Atomically lock the user row with FOR UPDATE and increment wallet credits."""
    if amount <= 0:
        raise ValueError("Credit addition amount must be positive.")

    stmt = select(User).where(User.id == user_id).with_for_update()
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None:
        raise UserNotFoundError(f"User {user_id} not found.")

    user.wallet_credits += amount
    await db.flush()
    return user.wallet_credits
