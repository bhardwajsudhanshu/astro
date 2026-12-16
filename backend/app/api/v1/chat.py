"""Streaming AI Astrologer Q&A endpoints with atomic SELECT FOR UPDATE credit deduction."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, get_db_session
from app.models import (
    BirthProfile,
    ChatMessage,
    ChatRole,
    ChatSession,
    KundliReport,
    NumerologyReport,
    PalmistryReport,
    User,
)
from app.schemas import (
    ChatMessageCreate,
    ChatSessionCreate,
    ChatSessionRead,
)
from app.services.ai_orchestrator import AIOrchestrationError, AIOrchestrator
from app.services.credit_service import (
    InsufficientCreditsError,
    add_credits_atomic,
    deduct_credits_atomic,
)

router = APIRouter(prefix="/chat", tags=["AI Astrologer Chat"])


def _format_sse(event: str, data: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post(
    "/sessions",
    response_model=ChatSessionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_chat_session(
    payload: ChatSessionCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ChatSessionRead:
    """Create a chat session pre-loaded with compressed context from saved reports."""
    kundli_raw = kundli_ai = palmistry_ai = numerology_raw = numerology_ai = None

    if payload.kundli_report_id is not None:
        res = await db.execute(
            select(KundliReport)
            .join(BirthProfile, KundliReport.profile_id == BirthProfile.id)
            .where(
                KundliReport.id == payload.kundli_report_id,
                BirthProfile.user_id == current_user.id,
            )
        )
        k_report = res.scalar_one_or_none()
        if k_report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Linked Kundli report not found.",
            )
        kundli_raw = k_report.raw_astronomical_json
        kundli_ai = k_report.ai_interpretation_json

    if payload.palmistry_report_id is not None:
        res = await db.execute(
            select(PalmistryReport).where(
                PalmistryReport.id == payload.palmistry_report_id,
                PalmistryReport.user_id == current_user.id,
            )
        )
        p_report = res.scalar_one_or_none()
        if p_report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Linked Palmistry report not found.",
            )
        palmistry_ai = p_report.ai_reading_json

    if payload.numerology_report_id is not None:
        res = await db.execute(
            select(NumerologyReport)
            .join(BirthProfile, NumerologyReport.profile_id == BirthProfile.id)
            .where(
                NumerologyReport.id == payload.numerology_report_id,
                BirthProfile.user_id == current_user.id,
            )
        )
        n_report = res.scalar_one_or_none()
        if n_report is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Linked Numerology report not found.",
            )
        numerology_raw = n_report.raw_numbers_json
        numerology_ai = n_report.ai_reading_json

    context_summary = AIOrchestrator.build_compressed_chat_context(
        kundli_raw=kundli_raw,
        kundli_ai=kundli_ai,
        palmistry_ai=palmistry_ai,
        numerology_raw=numerology_raw,
        numerology_ai=numerology_ai,
    )

    session = ChatSession(
        user_id=current_user.id,
        report_type=payload.report_type,
        kundli_report_id=payload.kundli_report_id,
        palmistry_report_id=payload.palmistry_report_id,
        numerology_report_id=payload.numerology_report_id,
        title=(payload.title or f"{payload.report_type.value.title()} Consultation")[:200],
        context_summary_json=context_summary,
        language=payload.language or current_user.preferred_language,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return ChatSessionRead(
        id=session.id,
        user_id=session.user_id,
        report_type=session.report_type,
        kundli_report_id=session.kundli_report_id,
        palmistry_report_id=session.palmistry_report_id,
        numerology_report_id=session.numerology_report_id,
        title=session.title,
        language=session.language,
        created_at=session.created_at,
        updated_at=session.updated_at,
        messages=[],
    )


@router.get("/sessions", response_model=list[ChatSessionRead])
async def list_chat_sessions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[ChatSessionRead]:
    """List user chat sessions ordered by most recent activity."""
    stmt = (
        select(ChatSession)
        .options(selectinload(ChatSession.messages))
        .where(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
    )
    result = await db.execute(stmt)
    return [ChatSessionRead.model_validate(s) for s in result.scalars().all()]


@router.get("/sessions/{session_id}", response_model=ChatSessionRead)
async def get_chat_session(
    session_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ChatSessionRead:
    """Fetch a single chat session with full message history."""
    stmt = (
        select(ChatSession)
        .options(selectinload(ChatSession.messages))
        .where(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id,
        )
    )
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found.",
        )
    return ChatSessionRead.model_validate(session)


@router.post("/sessions/{session_id}/messages/stream")
async def stream_chat_message(
    session_id: uuid.UUID,
    payload: ChatMessageCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> StreamingResponse:
    """Atomically deduct 1 credit via SELECT FOR UPDATE and stream GPT->Gemini response."""
    settings = get_settings()
    credit_cost = settings.CHAT_CREDIT_COST

    stmt = (
        select(ChatSession)
        .options(selectinload(ChatSession.messages))
        .where(
            ChatSession.id == session_id,
            ChatSession.user_id == current_user.id,
        )
    )
    result = await db.execute(stmt)
    chat_session = result.scalar_one_or_none()
    if chat_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found.",
        )

    history_snapshot = [
        {"role": msg.role.value, "content": msg.content}
        for msg in chat_session.messages
        if msg.role in {ChatRole.USER, ChatRole.ASSISTANT}
    ]
    context_summary = dict(chat_session.context_summary_json or {})
    session_language = chat_session.language

    try:
        remaining_credits = await deduct_credits_atomic(
            db=db,
            user_id=current_user.id,
            amount=credit_cost,
        )
    except InsufficientCreditsError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "code": "INSUFFICIENT_CREDITS",
                "message": str(exc),
                "wallet_credits": exc.current_credits,
                "required_credits": exc.required_credits,
            },
        ) from exc

    user_msg = ChatMessage(
        session_id=chat_session.id,
        role=ChatRole.USER,
        content=payload.content,
        credits_charged=credit_cost,
    )
    db.add(user_msg)
    await db.commit()

    user_id = current_user.id
    orchestrator = AIOrchestrator()

    async def event_generator() -> AsyncGenerator[str, None]:
        started = time.perf_counter()
        chunks: list[str] = []
        used_provider = "gemini"
        used_model = settings.GEMINI_MODEL_CHAT

        try:
            async for event in orchestrator.stream_followup_chat(
                context_summary=context_summary,
                history=history_snapshot,
                user_message=payload.content,
                language=session_language,
            ):
                chunks.append(event.token)
                used_provider = event.provider
                used_model = event.model
                yield _format_sse(
                    "token",
                    {
                        "delta": event.token,
                        "provider": event.provider,
                    },
                )

            full_reply = "".join(chunks).strip()
            latency_ms = int((time.perf_counter() - started) * 1000)

            async with AsyncSessionLocal() as write_db:
                assistant_msg = ChatMessage(
                    session_id=session_id,
                    role=ChatRole.ASSISTANT,
                    content=full_reply,
                    provider_used=used_provider,
                    model_used=used_model,
                    credits_charged=0,
                    latency_ms=latency_ms,
                )
                write_db.add(assistant_msg)
                await write_db.commit()
                await write_db.refresh(assistant_msg)

                yield _format_sse(
                    "done",
                    {
                        "message_id": str(assistant_msg.id),
                        "provider": used_provider,
                        "model": used_model,
                        "latency_ms": latency_ms,
                        "remaining_credits": remaining_credits,
                    },
                )
        except (AIOrchestrationError, Exception) as exc:
            # Refund credit atomically if no assistant output was generated
            refunded_balance = remaining_credits
            if not chunks:
                async with AsyncSessionLocal() as refund_db:
                    refunded_balance = await add_credits_atomic(
                        db=refund_db,
                        user_id=user_id,
                        amount=credit_cost,
                    )
                    await refund_db.commit()

            yield _format_sse(
                "error",
                {
                    "detail": str(exc),
                    "credit_refunded": not bool(chunks),
                    "remaining_credits": refunded_balance,
                },
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
