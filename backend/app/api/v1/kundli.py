"""Vedic Kundli endpoints: deterministic Swiss Ephemeris + Gemini structured interpretation."""

from __future__ import annotations

import asyncio
import uuid
from datetime import date, time
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db_session
from app.core.redis_client import cache_get_json, cache_set_json, check_rate_limit
from app.models import BirthProfile, KundliReport, User
from app.schemas import KundliGenerateRequest, KundliReportRead, RawKundliData
from app.services.ai_orchestrator import AIOrchestrationError, AIOrchestrator
from app.services.astro_engine import AstroEngine

router = APIRouter(prefix="/kundli", tags=["Kundli"])


class PublicKundliRequest(BaseModel):
    """Unauthenticated deterministic Kundli request for SEO /free-kundli tool."""

    dob: date
    tob: time
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    timezone_offset: float = Field(ge=-12.0, le=14.0)


@router.post(
    "/generate",
    response_model=KundliReportRead,
    status_code=status.HTTP_201_CREATED,
)
async def generate_kundli_report(
    payload: KundliGenerateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> KundliReportRead:
    """Compute Lahiri Kundli via Swiss Ephemeris and generate bilingual Gemini reading."""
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
            select(KundliReport)
            .where(
                KundliReport.profile_id == profile.id,
                KundliReport.language == target_lang,
            )
            .order_by(KundliReport.created_at.desc())
            .limit(1)
        )
        existing = existing_res.scalar_one_or_none()
        if existing is not None:
            return KundliReportRead.model_validate(existing)

    astro_engine = AstroEngine()
    raw_kundli = await asyncio.to_thread(
        astro_engine.calculate_kundli,
        dob=profile.dob,
        tob=profile.tob,
        latitude=profile.latitude,
        longitude=profile.longitude,
        timezone_offset=profile.timezone_offset,
    )

    orchestrator = AIOrchestrator()
    try:
        ai_result = await orchestrator.interpret_kundli(
            raw_kundli=raw_kundli,
            profile_name=profile.profile_name,
            language=target_lang,
        )
    except AIOrchestrationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    report = KundliReport(
        profile_id=profile.id,
        raw_astronomical_json=raw_kundli.model_dump(mode="json"),
        ai_interpretation_json=ai_result.data.model_dump(mode="json"),
        language=target_lang,
        ai_provider=ai_result.provider,
        ai_model=ai_result.model,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    validated = KundliReportRead.model_validate(report)
    await cache_set_json(
        f"kundli:report:{report.id}",
        validated.model_dump(mode="json"),
        ttl_seconds=3600,
    )
    return validated


@router.get("/profile/{profile_id}", response_model=list[KundliReportRead])
async def list_profile_kundli_reports(
    profile_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[KundliReportRead]:
    """List saved Kundli reports for a user-owned birth profile."""
    stmt = (
        select(KundliReport)
        .join(BirthProfile, KundliReport.profile_id == BirthProfile.id)
        .where(
            KundliReport.profile_id == profile_id,
            BirthProfile.user_id == current_user.id,
        )
        .order_by(KundliReport.created_at.desc())
    )
    result = await db.execute(stmt)
    return [KundliReportRead.model_validate(r) for r in result.scalars().all()]


@router.get("/{report_id}", response_model=KundliReportRead)
async def get_kundli_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> KundliReportRead:
    """Retrieve a saved Kundli report by ID."""
    stmt = (
        select(KundliReport)
        .join(BirthProfile, KundliReport.profile_id == BirthProfile.id)
        .where(
            KundliReport.id == report_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    result = await db.execute(stmt)
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kundli report not found.",
        )
    return KundliReportRead.model_validate(report)


@router.post("/public-free", response_model=RawKundliData)
async def compute_public_free_kundli(
    payload: PublicKundliRequest,
    request: Request,
) -> RawKundliData:
    """Rate-limited deterministic Swiss Ephemeris Kundli endpoint for SEO web tools."""
    client_ip = request.client.host if request.client else "unknown"
    allowed = await check_rate_limit(
        key=f"rl:public_kundli:{client_ip}",
        max_requests=30,
        window_seconds=60,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again in a minute.",
        )

    cache_key = (
        f"pub_kundli:{payload.dob}:{payload.tob}:{payload.latitude:.4f}:"
        f"{payload.longitude:.4f}:{payload.timezone_offset:.2f}"
    )
    cached = await cache_get_json(cache_key)
    if cached is not None:
        return RawKundliData.model_validate(cached)

    astro_engine = AstroEngine()
    raw = await asyncio.to_thread(
        astro_engine.calculate_kundli,
        dob=payload.dob,
        tob=payload.tob,
        latitude=payload.latitude,
        longitude=payload.longitude,
        timezone_offset=payload.timezone_offset,
    )
    await cache_set_json(cache_key, raw.model_dump(mode="json"), ttl_seconds=86400)
    return raw
