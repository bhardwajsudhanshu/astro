"""Numerology endpoints: deterministic Lo Shu/Chaldean/Pythagorean + AI reading."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db_session
from app.core.redis_client import check_rate_limit
from app.models import BirthProfile, GenderType, NumerologyReport, User
from app.schemas import (
    NumerologyGenerateRequest,
    NumerologyReportRead,
    RawNumerologyData,
)
from app.services.ai_orchestrator import AIOrchestrationError, AIOrchestrator
from app.services.numerology_engine import NumerologyEngine

router = APIRouter(prefix="/numerology", tags=["Numerology"])


class PublicNumerologyRequest(BaseModel):
    """Unauthenticated deterministic Lo Shu & Chaldean tool for SEO /numerology-calculator."""

    full_name: str = Field(min_length=1, max_length=150)
    dob: date
    gender: GenderType = GenderType.MALE


@router.post(
    "/generate",
    response_model=NumerologyReportRead,
    status_code=status.HTTP_201_CREATED,
)
async def generate_numerology_report(
    payload: NumerologyGenerateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> NumerologyReportRead:
    """Compute Lo Shu Grid & Chaldean/Pythagorean numbers, then generate AI reading."""
    prof_res = await db.execute(
        select(BirthProfile).where(
            BirthProfile.id == payload.profile_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    profile = prof_res.scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Birth profile not found.",
        )

    target_lang = payload.language or current_user.preferred_language
    if not payload.force_regenerate:
        existing_res = await db.execute(
            select(NumerologyReport)
            .where(
                NumerologyReport.profile_id == profile.id,
                NumerologyReport.language == target_lang,
            )
            .order_by(NumerologyReport.created_at.desc())
            .limit(1)
        )
        existing = existing_res.scalar_one_or_none()
        if existing is not None:
            return NumerologyReportRead.model_validate(existing)

    engine = NumerologyEngine()
    raw_numbers = engine.calculate(
        full_name=profile.profile_name,
        dob=profile.dob,
        gender=current_user.gender or payload.gender,
    )

    orchestrator = AIOrchestrator()
    try:
        ai_result = await orchestrator.interpret_numerology(
            raw_numbers=raw_numbers,
            language=target_lang,
        )
    except AIOrchestrationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    report = NumerologyReport(
        profile_id=profile.id,
        raw_numbers_json=raw_numbers.model_dump(mode="json"),
        ai_reading_json=ai_result.data.model_dump(mode="json"),
        language=target_lang,
        ai_provider=ai_result.provider,
        ai_model=ai_result.model,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return NumerologyReportRead.model_validate(report)


@router.get("/profile/{profile_id}", response_model=list[NumerologyReportRead])
async def list_profile_numerology_reports(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[NumerologyReportRead]:
    """List saved numerology reports for a user-owned birth profile."""
    stmt = (
        select(NumerologyReport)
        .join(BirthProfile, NumerologyReport.profile_id == BirthProfile.id)
        .where(
            NumerologyReport.profile_id == profile_id,
            BirthProfile.user_id == current_user.id,
        )
        .order_by(NumerologyReport.created_at.desc())
    )
    result = await db.execute(stmt)
    return [NumerologyReportRead.model_validate(r) for r in result.scalars().all()]


@router.get("/{report_id}", response_model=NumerologyReportRead)
async def get_numerology_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> NumerologyReportRead:
    """Fetch a single saved numerology report by ID."""
    stmt = (
        select(NumerologyReport)
        .join(BirthProfile, NumerologyReport.profile_id == BirthProfile.id)
        .where(
            NumerologyReport.id == report_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    result = await db.execute(stmt)
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Numerology report not found.",
        )
    return NumerologyReportRead.model_validate(report)


@router.post("/public-calculator", response_model=RawNumerologyData)
async def compute_public_numerology(
    payload: PublicNumerologyRequest,
    request: Request,
) -> RawNumerologyData:
    """Rate-limited deterministic Lo Shu & Chaldean calculator for SEO web pages."""
    client_ip = request.client.host if request.client else "unknown"
    allowed = await check_rate_limit(
        key=f"rl:public_numerology:{client_ip}",
        max_requests=40,
        window_seconds=60,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again shortly.",
        )

    engine = NumerologyEngine()
    return engine.calculate(
        full_name=payload.full_name,
        dob=payload.dob,
        gender=payload.gender,
    )
