"""CRUD endpoints for user Birth Profiles (self, partner, family charts)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db_session
from app.models import BirthProfile, User
from app.schemas import BirthProfileCreate, BirthProfileRead, BirthProfileUpdate

router = APIRouter(prefix="/profiles", tags=["Birth Profiles"])


@router.get("", response_model=list[BirthProfileRead])
async def list_profiles(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[BirthProfileRead]:
    """List all birth profiles belonging to the authenticated user."""
    stmt = (
        select(BirthProfile)
        .where(BirthProfile.user_id == current_user.id)
        .order_by(BirthProfile.is_primary.desc(), BirthProfile.created_at.desc())
    )
    result = await db.execute(stmt)
    profiles = result.scalars().all()
    return [BirthProfileRead.model_validate(p) for p in profiles]


@router.post(
    "",
    response_model=BirthProfileRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_profile(
    payload: BirthProfileCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> BirthProfileRead:
    """Create a new birth profile, automatically promoting first profile or enforcing primary uniqueness."""
    existing_res = await db.execute(
        select(BirthProfile.id).where(BirthProfile.user_id == current_user.id)
    )
    has_any = existing_res.first() is not None
    make_primary = payload.is_primary or not has_any

    if make_primary:
        await db.execute(
            update(BirthProfile)
            .where(BirthProfile.user_id == current_user.id, BirthProfile.is_primary.is_(True))
            .values(is_primary=False)
        )

    profile = BirthProfile(
        user_id=current_user.id,
        profile_name=payload.profile_name.strip(),
        dob=payload.dob,
        tob=payload.tob,
        place_name=payload.place_name.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        timezone_offset=payload.timezone_offset,
        timezone_name=payload.timezone_name,
        is_primary=make_primary,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return BirthProfileRead.model_validate(profile)


@router.get("/{profile_id}", response_model=BirthProfileRead)
async def get_profile(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> BirthProfileRead:
    """Get a single birth profile owned by the current user."""
    result = await db.execute(
        select(BirthProfile).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Birth profile not found.",
        )
    return BirthProfileRead.model_validate(profile)


@router.patch("/{profile_id}", response_model=BirthProfileRead)
async def update_profile(
    profile_id: uuid.UUID,
    payload: BirthProfileUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> BirthProfileRead:
    """Update birth details or mark a profile as primary."""
    result = await db.execute(
        select(BirthProfile).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Birth profile not found.",
        )

    update_data = payload.model_dump(exclude_unset=True)
    if update_data.get("is_primary") is True:
        await db.execute(
            update(BirthProfile)
            .where(
                BirthProfile.user_id == current_user.id,
                BirthProfile.id != profile_id,
                BirthProfile.is_primary.is_(True),
            )
            .values(is_primary=False)
        )

    for field, value in update_data.items():
        setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)
    return BirthProfileRead.model_validate(profile)


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> None:
    """Delete a birth profile and its associated reports."""
    result = await db.execute(
        select(BirthProfile).where(
            BirthProfile.id == profile_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Birth profile not found.",
        )
    await db.delete(profile)
    await db.commit()
