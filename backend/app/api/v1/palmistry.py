"""Multimodal Palmistry upload, Gemini Vision quality gate, and reading endpoints."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db_session
from app.models import DominantHand, LanguageCode, PalmistryReport, User
from app.schemas import PalmistryReportRead
from app.services.ai_orchestrator import AIOrchestrationError, AIOrchestrator

router = APIRouter(prefix="/palmistry", tags=["Palmistry"])

ALLOWED_PALM_MIME_TYPES: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MAX_PALM_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB


@router.post(
    "/analyze",
    response_model=PalmistryReportRead,
    status_code=status.HTTP_201_CREATED,
)
async def analyze_palm_image(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
    image: Annotated[UploadFile, File(...)],
    dominant_hand: Annotated[DominantHand, Form()] = DominantHand.RIGHT,
    language: Annotated[LanguageCode | None, Form()] = None,
) -> PalmistryReportRead:
    """Upload palm image, run Gemini Vision quality gate + Samudrika Shastra reading."""
    content_type = (image.content_type or "").lower()
    if content_type not in ALLOWED_PALM_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload JPEG, PNG, or WebP.",
        )

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(image_bytes) > MAX_PALM_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Palm image exceeds 10 MB size limit.",
        )

    settings = get_settings()
    ext = ALLOWED_PALM_MIME_TYPES[content_type]
    rel_dir = Path("palms") / str(current_user.id)
    abs_dir = Path(settings.UPLOAD_DIR) / rel_dir
    abs_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4()}{ext}"
    abs_path = abs_dir / filename
    abs_path.write_bytes(image_bytes)

    image_url = f"{settings.PUBLIC_BASE_URL.rstrip('/')}/uploads/{rel_dir.as_posix()}/{filename}"
    target_lang = language or current_user.preferred_language

    orchestrator = AIOrchestrator()
    try:
        ai_result = await orchestrator.analyze_palmistry(
            image_bytes=image_bytes,
            mime_type=content_type,
            dominant_hand=dominant_hand,
            language=target_lang,
        )
    except AIOrchestrationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    reading = ai_result.data
    report = PalmistryReport(
        user_id=current_user.id,
        image_storage_url=image_url,
        dominant_hand=dominant_hand,
        image_quality_score=float(reading.image_quality_score),
        ai_reading_json=reading.model_dump(mode="json"),
        language=target_lang,
        ai_provider=ai_result.provider,
        ai_model=ai_result.model,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return PalmistryReportRead.model_validate(report)


@router.get("", response_model=list[PalmistryReportRead])
async def list_palmistry_reports(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[PalmistryReportRead]:
    """List all palmistry reports for the authenticated user."""
    result = await db.execute(
        select(PalmistryReport)
        .where(PalmistryReport.user_id == current_user.id)
        .order_by(PalmistryReport.created_at.desc())
    )
    return [PalmistryReportRead.model_validate(r) for r in result.scalars().all()]


@router.get("/{report_id}", response_model=PalmistryReportRead)
async def get_palmistry_report(
    report_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> PalmistryReportRead:
    """Fetch a single palmistry report owned by the authenticated user."""
    result = await db.execute(
        select(PalmistryReport).where(
            PalmistryReport.id == report_id,
            PalmistryReport.user_id == current_user.id,
        )
    )
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Palmistry report not found.",
        )
    return PalmistryReportRead.model_validate(report)
