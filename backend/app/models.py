"""PostgreSQL ORM models for AstroAI using async SQLAlchemy 2.0."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class LanguageCode(str, enum.Enum):
    """Supported application and AI output languages."""

    EN = "en"
    HI = "hi"


class GenderType(str, enum.Enum):
    """User gender options for personalized Vedic/Palmistry interpretations."""

    MALE = "male"
    FEMALE = "female"
    NON_BINARY = "non_binary"
    PREFER_NOT_TO_SAY = "prefer_not_to_say"


class DominantHand(str, enum.Enum):
    """Active/dominant hand indicator for palmistry readings."""

    LEFT = "left"
    RIGHT = "right"


class ReportType(str, enum.Enum):
    """Report context type linked to an AI follow-up chat session."""

    KUNDLI = "kundli"
    PALMISTRY = "palmistry"
    NUMEROLOGY = "numerology"
    GENERAL = "general"


class ChatRole(str, enum.Enum):
    """Author role for messages in a chat session."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class PaymentGateway(str, enum.Enum):
    """Supported payment gateways across Web (Razorpay) and Mobile (Razorpay/RevenueCat)."""

    RAZORPAY = "razorpay"
    REVENUECAT = "revenuecat"


class TransactionStatus(str, enum.Enum):
    """Lifecycle status of a credit wallet purchase transaction."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


def _enum_values(enum_cls: type[enum.Enum]) -> list[str]:
    return [member.value for member in enum_cls]


class User(Base):
    """Registered AstroAI user account shared across Flutter mobile and Next.js web."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "email IS NOT NULL OR phone IS NOT NULL",
            name="ck_users_contact_required",
        ),
        CheckConstraint(
            "wallet_credits >= 0",
            name="ck_users_wallet_credits_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=True,
    )
    phone: Mapped[str | None] = mapped_column(
        String(32),
        unique=True,
        index=True,
        nullable=True,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    gender: Mapped[GenderType | None] = mapped_column(
        SAEnum(
            GenderType,
            name="gender_type_enum",
            values_callable=_enum_values,
        ),
        nullable=True,
    )
    preferred_language: Mapped[LanguageCode] = mapped_column(
        SAEnum(
            LanguageCode,
            name="language_code_enum",
            values_callable=_enum_values,
        ),
        nullable=False,
        default=LanguageCode.EN,
        server_default=text("'en'"),
    )
    wallet_credits: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10,
        server_default=text("10"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    birth_profiles: Mapped[list[BirthProfile]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    palmistry_reports: Mapped[list[PalmistryReport]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    transactions: Mapped[list[Transaction]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class BirthProfile(Base):
    """Saved birth details (self, partner, family) used for Kundli & Numerology calculations."""

    __tablename__ = "birth_profiles"
    __table_args__ = (
        CheckConstraint(
            "latitude >= -90.0 AND latitude <= 90.0",
            name="ck_birth_profiles_latitude_range",
        ),
        CheckConstraint(
            "longitude >= -180.0 AND longitude <= 180.0",
            name="ck_birth_profiles_longitude_range",
        ),
        CheckConstraint(
            "timezone_offset >= -12.0 AND timezone_offset <= 14.0",
            name="ck_birth_profiles_timezone_range",
        ),
        Index(
            "uq_birth_profiles_single_primary_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("is_primary = true"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    profile_name: Mapped[str] = mapped_column(String(120), nullable=False)
    dob: Mapped[date] = mapped_column(Date, nullable=False)
    tob: Mapped[time] = mapped_column(Time, nullable=False)
    place_name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float(precision=53), nullable=False)
    longitude: Mapped[float] = mapped_column(Float(precision=53), nullable=False)
    timezone_offset: Mapped[float] = mapped_column(Float(precision=53), nullable=False)
    timezone_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped[User] = relationship(back_populates="birth_profiles")
    kundli_reports: Mapped[list[KundliReport]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    numerology_reports: Mapped[list[NumerologyReport]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class KundliReport(Base):
    """Persisted deterministic Swiss Ephemeris chart data and Gemini AI interpretation."""

    __tablename__ = "kundli_reports"
    __table_args__ = (
        Index("ix_kundli_reports_profile_created", "profile_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("birth_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    raw_astronomical_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    ai_interpretation_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    language: Mapped[LanguageCode] = mapped_column(
        SAEnum(
            LanguageCode,
            name="language_code_enum",
            values_callable=_enum_values,
            create_type=False,
        ),
        nullable=False,
        default=LanguageCode.EN,
        server_default=text("'en'"),
    )
    ai_provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ai_model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    profile: Mapped[BirthProfile] = relationship(back_populates="kundli_reports")
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        back_populates="kundli_report",
    )


class PalmistryReport(Base):
    """Persisted multimodal Gemini Vision palmistry quality check and reading."""

    __tablename__ = "palmistry_reports"
    __table_args__ = (
        CheckConstraint(
            "image_quality_score >= 0.0 AND image_quality_score <= 1.0",
            name="ck_palmistry_quality_score_range",
        ),
        Index("ix_palmistry_reports_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    image_storage_url: Mapped[str] = mapped_column(Text, nullable=False)
    dominant_hand: Mapped[DominantHand] = mapped_column(
        SAEnum(
            DominantHand,
            name="dominant_hand_enum",
            values_callable=_enum_values,
        ),
        nullable=False,
    )
    image_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    ai_reading_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    language: Mapped[LanguageCode] = mapped_column(
        SAEnum(
            LanguageCode,
            name="language_code_enum",
            values_callable=_enum_values,
            create_type=False,
        ),
        nullable=False,
        default=LanguageCode.EN,
        server_default=text("'en'"),
    )
    ai_provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ai_model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped[User] = relationship(back_populates="palmistry_reports")
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        back_populates="palmistry_report",
    )


class NumerologyReport(Base):
    """Persisted deterministic Pythagorean/Chaldean/Lo Shu Grid and AI interpretation."""

    __tablename__ = "numerology_reports"
    __table_args__ = (
        Index("ix_numerology_reports_profile_created", "profile_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("birth_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    raw_numbers_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    ai_reading_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    language: Mapped[LanguageCode] = mapped_column(
        SAEnum(
            LanguageCode,
            name="language_code_enum",
            values_callable=_enum_values,
            create_type=False,
        ),
        nullable=False,
        default=LanguageCode.EN,
        server_default=text("'en'"),
    )
    ai_provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ai_model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    profile: Mapped[BirthProfile] = relationship(back_populates="numerology_reports")
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        back_populates="numerology_report",
    )


class ChatSession(Base):
    """Conversational AI Astrologer session bound to a specific report context."""

    __tablename__ = "chat_sessions"
    __table_args__ = (
        Index("ix_chat_sessions_user_updated", "user_id", "updated_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    report_type: Mapped[ReportType] = mapped_column(
        SAEnum(
            ReportType,
            name="report_type_enum",
            values_callable=_enum_values,
        ),
        nullable=False,
        default=ReportType.GENERAL,
    )
    kundli_report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("kundli_reports.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    palmistry_report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("palmistry_reports.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    numerology_report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("numerology_reports.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    context_summary_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    language: Mapped[LanguageCode] = mapped_column(
        SAEnum(
            LanguageCode,
            name="language_code_enum",
            values_callable=_enum_values,
            create_type=False,
        ),
        nullable=False,
        default=LanguageCode.EN,
        server_default=text("'en'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped[User] = relationship(back_populates="chat_sessions")
    kundli_report: Mapped[KundliReport | None] = relationship(
        back_populates="chat_sessions",
    )
    palmistry_report: Mapped[PalmistryReport | None] = relationship(
        back_populates="chat_sessions",
    )
    numerology_report: Mapped[NumerologyReport | None] = relationship(
        back_populates="chat_sessions",
    )
    messages: Mapped[list[ChatMessage]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ChatMessage.created_at",
    )


class ChatMessage(Base):
    """Individual message within an AI Astrologer chat session."""

    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_messages_session_created", "session_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    role: Mapped[ChatRole] = mapped_column(
        SAEnum(
            ChatRole,
            name="chat_role_enum",
            values_callable=_enum_values,
        ),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    provider_used: Mapped[str | None] = mapped_column(String(32), nullable=True)
    model_used: Mapped[str | None] = mapped_column(String(64), nullable=True)
    credits_charged: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    session: Mapped[ChatSession] = relationship(back_populates="messages")


class Transaction(Base):
    """Credit wallet top-up ledger across Razorpay (India/Web) and RevenueCat (iOS/Android)."""

    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_transactions_amount_non_negative"),
        CheckConstraint(
            "credits_added >= 0",
            name="ck_transactions_credits_non_negative",
        ),
        Index("ix_transactions_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    gateway: Mapped[PaymentGateway] = mapped_column(
        SAEnum(
            PaymentGateway,
            name="payment_gateway_enum",
            values_callable=_enum_values,
        ),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    credits_added: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[TransactionStatus] = mapped_column(
        SAEnum(
            TransactionStatus,
            name="transaction_status_enum",
            values_callable=_enum_values,
        ),
        nullable=False,
        default=TransactionStatus.PENDING,
        server_default=text("'pending'"),
    )
    gateway_order_id: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True,
        nullable=False,
    )
    gateway_payment_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user: Mapped[User] = relationship(back_populates="transactions")


class BPHSChapter(Base):
    """Cleaned chapter metadata and full text from Brihat Parashara Hora Shastra (Vol. 1)."""

    __tablename__ = "bphs_chapters"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    chapter_number: Mapped[int] = mapped_column(
        Integer,
        unique=True,
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    start_page: Mapped[int] = mapped_column(Integer, nullable=False)
    end_page: Mapped[int] = mapped_column(Integer, nullable=False)
    full_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    rules: Mapped[list[BPHSRule]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    passages: Mapped[list[BPHSPassage]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class BPHSRule(Base):
    """Structured deterministic Jyotish rule/shloka extracted from BPHS for zero-LLM-cost lookup."""

    __tablename__ = "bphs_rules"
    __table_args__ = (
        Index("ix_bphs_rules_category_chapter", "rule_category", "chapter_number"),
        Index(
            "ix_bphs_rules_condition_gin",
            "condition_json",
            postgresql_using="gin",
        ),
        Index(
            "ix_bphs_rules_search_gin",
            "search_vector",
            postgresql_using="gin",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    rule_code: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        index=True,
        nullable=False,
    )
    chapter_number: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("bphs_chapters.chapter_number", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    shloka_range: Mapped[str] = mapped_column(String(64), nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    rule_category: Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    condition_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    shloka_text: Mapped[str] = mapped_column(Text, nullable=False)
    commentary_notes: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    search_vector: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', coalesce(title, '') || ' ' || "
            "coalesce(shloka_text, '') || ' ' || coalesce(commentary_notes, ''))",
            persisted=True,
        ),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    chapter: Mapped[BPHSChapter] = relationship(back_populates="rules")


class BPHSPassage(Base):
    """Complete page-level cleaned text chunks from BPHS for full-text citation search."""

    __tablename__ = "bphs_passages"
    __table_args__ = (
        Index("ix_bphs_passages_chapter_page", "chapter_number", "page_number"),
        Index(
            "ix_bphs_passages_search_gin",
            "search_vector",
            postgresql_using="gin",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    chapter_number: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("bphs_chapters.chapter_number", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    heading: Mapped[str] = mapped_column(String(300), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    search_vector: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', coalesce(heading, '') || ' ' || coalesce(content, ''))",
            persisted=True,
        ),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    chapter: Mapped[BPHSChapter] = relationship(back_populates="passages")
