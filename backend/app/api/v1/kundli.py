"""Vedic Kundli endpoints: deterministic Swiss Ephemeris + Gemini structured interpretation."""

from __future__ import annotations

import asyncio
import re
import uuid
from datetime import date, time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db_session
from app.core.redis_client import cache_get_json, cache_set_json, check_rate_limit
from app.models import BirthProfile, KundliReport, LanguageCode, User
from app.schemas import (
    BPHSMatchedDossier,
    BirthProfileRead,
    DirectResultsReport,
    KundliAIInterpretation,
    KundliGenerateRequest,
    KundliReportRead,
    MarriageReport,
    RawKundliData,
    RemedyItem,
)
from app.services.ai_orchestrator import AIOrchestrationError, AIOrchestrator
from app.services.astro_engine import AstroEngine
from app.services.bphs_matcher import BPHSMatcherService
from app.services.direct_results_engine import DirectResultsEngine
from app.services.marriage_engine import MarriageAnalysisEngine
from app.services.hindi_localization import (
    hi_nakshatra,
    hi_planet,
    hi_planet_list,
    hi_sign,
    localize_raw_kundli_copy_hi,
    localize_text_terms_hi,
)
from app.services.kundli_pdf_service import KundliPdfService

router = APIRouter(prefix="/kundli", tags=["Kundli"])


class PublicKundliRequest(BaseModel):
    """Unauthenticated deterministic Kundli request for SEO /free-kundli tool."""

    dob: date
    tob: time
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    timezone_offset: float = Field(ge=-12.0, le=14.0)
    language: LanguageCode = LanguageCode.EN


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
            raw_json = existing.raw_astronomical_json or {}
            ext_json = raw_json.get("comprehensive_extras") or {}
            moon_houses = (ext_json.get("moon_chart") or {}).get("houses") or []
            has_short_names = any(
                len(str(p)) <= 5 and str(p) not in ("Sun", "Moon", "Mars", "Rahu", "Ketu")
                for h in moon_houses
                for p in (h.get("planets_in_house") or [])
            )
            if not raw_json.get("comprehensive_extras") or not raw_json.get("direct_results") or not raw_json.get("marriage_report") or has_short_names:
                upgraded = await asyncio.to_thread(
                    AstroEngine().calculate_kundli,
                    dob=profile.dob,
                    tob=profile.tob,
                    latitude=profile.latitude,
                    longitude=profile.longitude,
                    timezone_offset=profile.timezone_offset,
                    full_name=profile.profile_name,
                    gender=current_user.gender,
                )
                existing.raw_astronomical_json = upgraded.model_dump(mode="json")
                await db.commit()
                await db.refresh(existing)
            validated_existing = KundliReportRead.model_validate(existing)
            if target_lang == LanguageCode.HI:
                dossier_hi = await BPHSMatcherService().match_chart(
                    db=db,
                    raw_kundli=validated_existing.raw_astronomical_json,
                    language=LanguageCode.HI,
                )
                loc_raw = localize_raw_kundli_copy_hi(validated_existing.raw_astronomical_json)
                loc_raw.direct_results = dossier_hi.direct_results  # type: ignore[attr-defined]
                loc_raw.marriage_report = await asyncio.to_thread(  # type: ignore[attr-defined]
                    MarriageAnalysisEngine.evaluate,
                    validated_existing.raw_astronomical_json,
                    gender=current_user.gender.value,
                    language=LanguageCode.HI,
                )
                validated_existing.raw_astronomical_json = loc_raw  # type: ignore[assignment]
            return validated_existing

    astro_engine = AstroEngine()
    raw_kundli = await asyncio.to_thread(
        astro_engine.calculate_kundli,
        dob=profile.dob,
        tob=profile.tob,
        latitude=profile.latitude,
        longitude=profile.longitude,
        timezone_offset=profile.timezone_offset,
        full_name=profile.profile_name,
        gender=current_user.gender,
    )

    orchestrator = AIOrchestrator()
    try:
        ai_result = await orchestrator.interpret_kundli(
            raw_kundli=raw_kundli,
            profile_name=profile.profile_name,
            language=target_lang,
        )
        ai_data = ai_result.data.model_dump(mode="json")
        ai_provider = ai_result.provider
        ai_model = ai_result.model
    except AIOrchestrationError:
        dossier = await BPHSMatcherService().match_chart(
            db=db, raw_kundli=raw_kundli, language=target_lang
        )
        ai_data = _build_bphs_fallback_interpretation(
            raw_kundli=raw_kundli,
            dossier=dossier,
            language=target_lang,
        ).model_dump(mode="json")
        ai_provider = "bphs_postgres"
        ai_model = "bphs_vol1_deterministic"

    report = KundliReport(
        profile_id=profile.id,
        raw_astronomical_json=raw_kundli.model_dump(mode="json"),
        ai_interpretation_json=ai_data,
        language=target_lang,
        ai_provider=ai_provider,
        ai_model=ai_model,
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
    if target_lang == LanguageCode.HI:
        dossier_hi = await BPHSMatcherService().match_chart(
            db=db,
            raw_kundli=validated.raw_astronomical_json,
            language=LanguageCode.HI,
        )
        loc_raw = localize_raw_kundli_copy_hi(validated.raw_astronomical_json)
        loc_raw.direct_results = dossier_hi.direct_results  # type: ignore[attr-defined]
        loc_raw.marriage_report = await asyncio.to_thread(  # type: ignore[attr-defined]
            MarriageAnalysisEngine.evaluate,
            validated.raw_astronomical_json,
            gender=current_user.gender.value,
            language=LanguageCode.HI,
        )
        validated.raw_astronomical_json = loc_raw  # type: ignore[assignment]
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


@router.get("/{report_id}/bphs-dossier", response_model=BPHSMatchedDossier)
async def get_kundli_bphs_dossier(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    language: Annotated[LanguageCode | None, Query()] = None,
) -> BPHSMatchedDossier:
    """Return all deterministic BPHS Vol. 1 rules matched from PostgreSQL (0 AI tokens)."""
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

    raw_kundli = RawKundliData.model_validate(report.raw_astronomical_json)
    if (
        raw_kundli.bphs_extended is None
        or raw_kundli.comprehensive_extras is None
        or raw_kundli.direct_results is None
    ):
        prof_res = await db.execute(
            select(BirthProfile).where(BirthProfile.id == report.profile_id)
        )
        profile = prof_res.scalar_one()
        raw_kundli = await asyncio.to_thread(
            AstroEngine().calculate_kundli,
            dob=profile.dob,
            tob=profile.tob,
            latitude=profile.latitude,
            longitude=profile.longitude,
            timezone_offset=profile.timezone_offset,
            full_name=profile.profile_name,
            gender=current_user.gender,
        )

    target_lang = language or report.language or current_user.preferred_language
    matcher = BPHSMatcherService()
    return await matcher.match_chart(db=db, raw_kundli=raw_kundli, language=target_lang)


@router.get("/{report_id}/direct-results", response_model=DirectResultsReport)
async def get_kundli_direct_results(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    language: Annotated[LanguageCode | None, Query()] = None,
) -> DirectResultsReport:
    """Return definitive positive/negative results cross-checked against BPHS, Vakri, Yuti, Drishti, Dashas & Live Gochar."""
    dossier = await get_kundli_bphs_dossier(
        report_id=report_id,
        current_user=current_user,
        db=db,
        language=language,
    )
    assert dossier.direct_results is not None
    return dossier.direct_results


@router.get("/{report_id}/marriage", response_model=MarriageReport)
async def get_kundli_marriage_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    language: Annotated[LanguageCode | None, Query()] = None,
) -> MarriageReport:
    """Return dedicated deterministic Marriage Year, Month Windows, Partner Profile & Relationship Forecast."""
    stmt = (
        select(KundliReport)
        .join(BirthProfile, KundliReport.profile_id == BirthProfile.id)
        .where(
            KundliReport.id == report_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    report = (await db.execute(stmt)).scalar_one_or_none()
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kundli report not found.",
        )
    raw_kundli = RawKundliData.model_validate(report.raw_astronomical_json)
    target_lang = language or report.language or current_user.preferred_language
    return await asyncio.to_thread(
        MarriageAnalysisEngine.evaluate,
        raw_kundli,
        gender=current_user.gender.value,
        language=target_lang,
    )


@router.get("/{report_id}/pdf")
async def download_kundli_bphs_pdf(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    chart_style: Annotated[Literal["north", "south"], Query()] = "north",
    language: Annotated[LanguageCode | None, Query()] = None,
) -> Response:
    """Generate and stream the complete branded BPHS Vol. 1 Kundli PDF (0 AI tokens)."""
    stmt = (
        select(KundliReport, BirthProfile)
        .join(BirthProfile, KundliReport.profile_id == BirthProfile.id)
        .where(
            KundliReport.id == report_id,
            BirthProfile.user_id == current_user.id,
        )
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kundli report not found.",
        )

    report, profile = row
    target_lang = language or report.language or current_user.preferred_language
    raw_kundli = RawKundliData.model_validate(report.raw_astronomical_json)
    if (
        raw_kundli.bphs_extended is None
        or raw_kundli.comprehensive_extras is None
        or raw_kundli.direct_results is None
    ):
        raw_kundli = await asyncio.to_thread(
            AstroEngine().calculate_kundli,
            dob=profile.dob,
            tob=profile.tob,
            latitude=profile.latitude,
            longitude=profile.longitude,
            timezone_offset=profile.timezone_offset,
            full_name=profile.profile_name,
            gender=current_user.gender,
        )

    dossier = await BPHSMatcherService().match_chart(
        db=db, raw_kundli=raw_kundli, language=target_lang
    )
    ai_interp = (
        KundliAIInterpretation.model_validate(report.ai_interpretation_json)
        if report.ai_interpretation_json
        else None
    )
    if target_lang == LanguageCode.HI:
        raw_for_pdf = localize_raw_kundli_copy_hi(raw_kundli)
        raw_for_pdf.direct_results = dossier.direct_results  # type: ignore[attr-defined]
        raw_for_pdf.marriage_report = await asyncio.to_thread(  # type: ignore[attr-defined]
            MarriageAnalysisEngine.evaluate,
            raw_kundli,
            gender=current_user.gender.value,
            language=LanguageCode.HI,
        )
        if report.language != LanguageCode.HI:
            ai_interp = _build_bphs_fallback_interpretation(
                raw_kundli=raw_kundli,
                dossier=dossier,
                language=LanguageCode.HI,
            )
    else:
        raw_for_pdf = raw_kundli
        if raw_for_pdf.marriage_report is None:
            raw_for_pdf.marriage_report = await asyncio.to_thread(
                MarriageAnalysisEngine.evaluate,
                raw_for_pdf,
                gender=current_user.gender.value,
                language=LanguageCode.EN,
            )

    pdf_bytes = await asyncio.to_thread(
        KundliPdfService().generate_pdf,
        profile_name=profile.profile_name,
        birth_profile=BirthProfileRead.model_validate(profile),
        raw_kundli=raw_for_pdf,
        dossier=dossier,
        ai_interpretation=ai_interp,
        chart_style=chart_style,
        language=target_lang,
    )

    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", profile.profile_name).strip("_") or "Native"
    suffix = "_HI" if target_lang == LanguageCode.HI else ""
    filename = f"AstroAI_BPHS_Kundli_{safe_name}{suffix}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _build_bphs_fallback_interpretation(
    raw_kundli: RawKundliData,
    dossier: BPHSMatchedDossier,
    language: LanguageCode = LanguageCode.EN,
) -> KundliAIInterpretation:
    """Assemble structured synthesis directly from matched BPHS PostgreSQL rules if Gemini is offline."""
    dasha = raw_kundli.vimshottari_dasha.current_active
    ext = raw_kundli.bphs_extended

    if language == LanguageCode.HI:
        yogakarakas = (
            hi_planet_list(ext.lagna_functional_profile.yogakarakas) if ext else "कोई नहीं"
        )

        def _pick_hi(house_num: int, fallback: str) -> str:
            parts = [
                f"[बृहत् पाराशर अध्याय {r.chapter_number} श्लोक {r.shloka_range}] {localize_text_terms_hi(r.title)} — {r.match_reason}"
                for r in dossier.bhava_lord_effects
                if (f"{house_num}वें भाव" in r.match_reason or f"House {house_num} Lord" in r.match_reason)
            ]
            return "\n\n".join(parts) if parts else fallback

        asc = raw_kundli.ascendant
        moon = raw_kundli.planets["Moon"]
        h10 = raw_kundli.d1_chart.houses[9]
        h7 = raw_kundli.d1_chart.houses[6]
        h6 = raw_kundli.d1_chart.houses[5]
        return KundliAIInterpretation(
            executive_summary=(
                f"आपका लग्न {hi_sign(asc.sign_name)} ({asc.formatted_degree}) एवं लग्न नक्षत्र {hi_nakshatra(asc.nakshatra.name)} है। "
                f"चन्द्र {hi_sign(moon.sign_name)} राशि में ({hi_nakshatra(raw_kundli.vimshottari_dasha.birth_nakshatra)} नक्षत्र) स्थित हैं। "
                f"वर्तमान विंशोत्तरी दशा: {hi_planet(dasha.mahadasha)} महादशा / {hi_planet(dasha.antardasha)} अंतर्दशा। "
                f"योगकारक ग्रह: {yogakarakas}। कुल {dossier.total_rules_matched} बृहत् पाराशर शास्त्र नियम मिलान किए गए।"
            ),
            core_personality_and_lagna=_pick_hi(
                1,
                f"{hi_sign(asc.sign_name)} लग्न जिसके स्वामी {hi_planet(asc.sign_lord)} हैं।",
            ),
            career_and_financial_growth=_pick_hi(
                10,
                f"दशम भाव {hi_sign(h10.sign_name)} राशि में है जिसके स्वामी {hi_planet(h10.sign_lord)} हैं।",
            ),
            marriage_and_relationships=_pick_hi(
                7,
                f"सप्तम भाव {hi_sign(h7.sign_name)} राशि में है जिसके स्वामी {hi_planet(h7.sign_lord)} हैं।",
            ),
            health_tendencies=_pick_hi(
                6,
                f"षष्ठ भाव {hi_sign(h6.sign_name)} राशि में है जिसके स्वामी {hi_planet(h6.sign_lord)} हैं।",
            ),
            active_dasha_forecast=(
                f"वर्तमान में {hi_planet(dasha.mahadasha)} महादशा ({dasha.mahadasha_start} से {dasha.mahadasha_end}) "
                f"एवं {hi_planet(dasha.antardasha)} अंतर्दशा ({dasha.antardasha_start} से {dasha.antardasha_end}) चल रही है।"
            ),
            yoga_and_dosha_insights=[
                f"{y.sanskrit_name}: {localize_text_terms_hi(y.details)}" for y in raw_kundli.yogas if y.is_present
            ],
            traditional_vedic_remedies=[
                RemedyItem(
                    category="mantra",
                    title=f"लग्नेश ({hi_planet(asc.sign_lord)}) की आराधना",
                    instruction=f"नियमित रूप से {hi_planet(asc.sign_lord)} के वैदिक मंत्र का जप करें एवं सात्विक दान-पुण्य अपनाएं।",
                    recommended_day=None,
                )
            ],
        )

    yogakarakas = (
        ", ".join(ext.lagna_functional_profile.yogakarakas) if ext else "None"
    )

    def _pick_for_house(house_num: int, fallback: str) -> str:
        parts = [
            f"[BPHS Ch.{r.chapter_number} S.{r.shloka_range}] {r.shloka_text[:550]}"
            for r in dossier.bhava_lord_effects
            if f"House {house_num} Lord" in r.match_reason
        ]
        return "\n\n".join(parts) if parts else fallback

    return KundliAIInterpretation(
        executive_summary=(
            f"Ascendant is {raw_kundli.ascendant.sign_name} ({raw_kundli.ascendant.formatted_degree}) "
            f"in {raw_kundli.ascendant.nakshatra.name} Nakshatra. Moon is in "
            f"{raw_kundli.planets['Moon'].sign_name} ({raw_kundli.vimshottari_dasha.birth_nakshatra}). "
            f"Active Vimshottari period: {dasha.mahadasha} MD / {dasha.antardasha} AD. "
            f"Yogakaraka planet(s): {yogakarakas}. Matched {dossier.total_rules_matched} BPHS rules."
        ),
        core_personality_and_lagna=_pick_for_house(
            1,
            f"Lagna in {raw_kundli.ascendant.sign_name} ruled by {raw_kundli.ascendant.sign_lord}.",
        ),
        career_and_financial_growth=_pick_for_house(
            10,
            f"10th House falls in {raw_kundli.d1_chart.houses[9].sign_name} ruled by {raw_kundli.d1_chart.houses[9].sign_lord}.",
        ),
        marriage_and_relationships=_pick_for_house(
            7,
            f"7th House falls in {raw_kundli.d1_chart.houses[6].sign_name} ruled by {raw_kundli.d1_chart.houses[6].sign_lord}.",
        ),
        health_tendencies=_pick_for_house(
            6,
            f"6th House falls in {raw_kundli.d1_chart.houses[5].sign_name} ruled by {raw_kundli.d1_chart.houses[5].sign_lord}.",
        ),
        active_dasha_forecast=(
            f"Currently running {dasha.mahadasha} Mahadasha ({dasha.mahadasha_start} to {dasha.mahadasha_end}) "
            f"and {dasha.antardasha} Antardasha ({dasha.antardasha_start} to {dasha.antardasha_end})."
        ),
        yoga_and_dosha_insights=[
            f"{y.name}: {y.details}" for y in raw_kundli.yogas if y.is_present
        ],
        traditional_vedic_remedies=[
            RemedyItem(
                category="mantra",
                title=f"Honor Lagna Lord ({raw_kundli.ascendant.sign_lord})",
                instruction=f"Recite the traditional Vedic mantra for {raw_kundli.ascendant.sign_lord} and practice mindful charity.",
                recommended_day=None,
            )
        ],
    )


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
        f"pub_kundli_v5:{payload.language.value}:{payload.dob}:{payload.tob}:{payload.latitude:.4f}:"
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
    if payload.language == LanguageCode.HI:
        raw_en = raw
        raw = localize_raw_kundli_copy_hi(raw_en)  # type: ignore[assignment]
        raw.direct_results = DirectResultsEngine.evaluate(raw_en, language=LanguageCode.HI)
        raw.marriage_report = await asyncio.to_thread(
            MarriageAnalysisEngine.evaluate,
            raw_en,
            language=LanguageCode.HI,
        )

    await cache_set_json(cache_key, raw.model_dump(mode="json"), ttl_seconds=86400)
    return raw
