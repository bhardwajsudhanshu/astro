"""Pydantic v2 validation, API contract, and AI structured output schemas for AstroAI."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.models import (
    ChatRole,
    DominantHand,
    GenderType,
    LanguageCode,
    PaymentGateway,
    ReportType,
    TransactionStatus,
)


# ---------------------------------------------------------------------------
# Shared Base & Auth / User Schemas
# ---------------------------------------------------------------------------


class ORMBaseSchema(BaseModel):
    """Base schema configured for SQLAlchemy ORM attribute extraction."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class UserRegisterRequest(BaseModel):
    """Payload to create a new AstroAI account via email or phone."""

    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=24)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    gender: GenderType | None = None
    preferred_language: LanguageCode = LanguageCode.EN

    @model_validator(mode="after")
    def validate_contact_present(self) -> UserRegisterRequest:
        if not self.email and not self.phone:
            raise ValueError("Either email or phone must be provided.")
        return self


class UserLoginRequest(BaseModel):
    """Payload for email/phone + password authentication."""

    identifier: str = Field(
        min_length=3,
        max_length=255,
        description="Registered email address or E.164 phone number.",
    )
    password: str = Field(min_length=8, max_length=128)


class UserUpdateRequest(BaseModel):
    """Updatable user profile fields."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    gender: GenderType | None = None
    preferred_language: LanguageCode | None = None


class UserRead(ORMBaseSchema):
    """Public user profile returned by auth and profile endpoints."""

    id: uuid.UUID
    email: EmailStr | None = None
    phone: str | None = None
    full_name: str
    gender: GenderType | None = None
    preferred_language: LanguageCode
    wallet_credits: int
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access/refresh token pair alongside the authenticated user."""

    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserRead


class WalletBalanceResponse(BaseModel):
    """Current credit wallet state."""

    user_id: uuid.UUID
    wallet_credits: int


# ---------------------------------------------------------------------------
# Birth Profile Schemas
# ---------------------------------------------------------------------------


class BirthProfileCreate(BaseModel):
    """Input payload for storing a birth chart profile."""

    profile_name: str = Field(min_length=1, max_length=120)
    dob: date
    tob: time
    place_name: str = Field(min_length=2, max_length=255)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    timezone_offset: float = Field(
        ge=-12.0,
        le=14.0,
        description="UTC offset in decimal hours (e.g., 5.5 for IST).",
    )
    timezone_name: str | None = Field(default=None, max_length=64)
    is_primary: bool = False


class BirthProfileUpdate(BaseModel):
    """Partial update payload for an existing birth profile."""

    profile_name: str | None = Field(default=None, min_length=1, max_length=120)
    dob: date | None = None
    tob: time | None = None
    place_name: str | None = Field(default=None, min_length=2, max_length=255)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone_offset: float | None = Field(default=None, ge=-12.0, le=14.0)
    timezone_name: str | None = Field(default=None, max_length=64)
    is_primary: bool | None = None


class BirthProfileRead(ORMBaseSchema):
    """Stored birth profile response."""

    id: uuid.UUID
    user_id: uuid.UUID
    profile_name: str
    dob: date
    tob: time
    place_name: str
    latitude: float
    longitude: float
    timezone_offset: float
    timezone_name: str | None = None
    is_primary: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Deterministic Astronomical Engine Schemas (Swiss Ephemeris - Lahiri)
# ---------------------------------------------------------------------------


class NakshatraInfo(BaseModel):
    """Sidereal Nakshatra and Pada (1-4) metadata for a celestial point."""

    index: int = Field(ge=1, le=27)
    name: str
    lord: str
    pada: int = Field(ge=1, le=4)
    degree_in_nakshatra: float = Field(ge=0.0, lt=13.34)


class PlanetPosition(BaseModel):
    """Exact sidereal longitude, dignity, house placements, and Nakshatra."""

    name: str
    sanskrit_name: str
    longitude: float = Field(ge=0.0, lt=360.0)
    degree_in_sign: float = Field(ge=0.0, lt=30.0)
    formatted_degree: str
    speed_longitude: float
    sign_index: int = Field(ge=1, le=12)
    sign_name: str
    sign_lord: str
    is_retrograde: bool
    is_combust: bool
    dignity: Literal[
        "exalted",
        "moolatrikona",
        "own_sign",
        "friend",
        "neutral",
        "enemy",
        "debilitated",
    ]
    whole_sign_house: int = Field(ge=1, le=12)
    bhava_chalit_house: int = Field(ge=1, le=12)
    navamsa_sign_index: int = Field(ge=1, le=12)
    navamsa_sign_name: str
    navamsa_house: int = Field(ge=1, le=12)
    nakshatra: NakshatraInfo


class HousePlacement(BaseModel):
    """House slot used by D1, D9, and Bhava Chalit chart renderers."""

    house_number: int = Field(ge=1, le=12)
    sign_index: int = Field(ge=1, le=12)
    sign_name: str
    sign_lord: str
    cusp_longitude: float = Field(ge=0.0, lt=360.0)
    planets_in_house: list[str] = Field(default_factory=list)


class ChartData(BaseModel):
    """Structured divisional or Bhava chart layout."""

    chart_type: Literal["D1", "D9", "BHAVA_CHALIT"]
    ascendant_sign_index: int = Field(ge=1, le=12)
    ascendant_sign_name: str
    houses: list[HousePlacement] = Field(min_length=12, max_length=12)


class PratyantardashaPeriod(BaseModel):
    """Level-3 Vimshottari sub-sub-period."""

    planet: str
    start_date: date
    end_date: date
    duration_days: int = Field(ge=0)


class AntardashaPeriod(BaseModel):
    """Level-2 Vimshottari Bhukti period containing Pratyantardashas."""

    planet: str
    start_date: date
    end_date: date
    duration_days: int = Field(ge=0)
    pratyantardashas: list[PratyantardashaPeriod] = Field(default_factory=list)


class MahadashaPeriod(BaseModel):
    """Level-1 Vimshottari Mahadasha period containing Antardashas."""

    planet: str
    start_date: date
    end_date: date
    years: float = Field(gt=0.0)
    is_balance_at_birth: bool = False
    antardashas: list[AntardashaPeriod] = Field(default_factory=list)


class ActiveDashaSnapshot(BaseModel):
    """Current running Mahadasha, Antardasha, and Pratyantardasha at query time."""

    reference_date: date
    mahadasha: str
    mahadasha_start: date
    mahadasha_end: date
    antardasha: str
    antardasha_start: date
    antardasha_end: date
    pratyantardasha: str
    pratyantardasha_start: date
    pratyantardasha_end: date


class DashaTimeline(BaseModel):
    """Full 120-year Vimshottari Dasha tree from birth."""

    system: Literal["Vimshottari"] = "Vimshottari"
    birth_nakshatra: str
    birth_nakshatra_lord: str
    moon_longitude: float
    balance_years_at_birth: float
    current_active: ActiveDashaSnapshot
    mahadashas: list[MahadashaPeriod]


class YogaDetectionResult(BaseModel):
    """Deterministic Vedic Yoga and Dosha evaluation record."""

    code: str
    name: str
    sanskrit_name: str
    category: Literal["auspicious", "dosha"]
    is_present: bool
    severity: Literal["high", "moderate", "mild", "cancelled", "none"]
    involved_planets: list[str] = Field(default_factory=list)
    houses_involved: list[int] = Field(default_factory=list)
    details: str


class VargaPlanetPlacement(BaseModel):
    """Sign placement (1..12) across all 16 Parashari Shodashvarga divisions."""

    D1: int = Field(ge=1, le=12)
    D2: int = Field(ge=1, le=12)
    D3: int = Field(ge=1, le=12)
    D4: int = Field(ge=1, le=12)
    D7: int = Field(ge=1, le=12)
    D9: int = Field(ge=1, le=12)
    D10: int = Field(ge=1, le=12)
    D12: int = Field(ge=1, le=12)
    D16: int = Field(ge=1, le=12)
    D20: int = Field(ge=1, le=12)
    D24: int = Field(ge=1, le=12)
    D27: int = Field(ge=1, le=12)
    D30: int = Field(ge=1, le=12)
    D40: int = Field(ge=1, le=12)
    D45: int = Field(ge=1, le=12)
    D60: int = Field(ge=1, le=12)


class VimsopakaStrength(BaseModel):
    """BPHS Ch. 7 Vimsopaka Bala (out of 20.0) across Varga groups."""

    planet: str
    shadvarga: float
    saptavarga: float
    dasavarga: float
    shodashvarga: float


class ShadbalaResult(BaseModel):
    """BPHS Ch. 27-28 Six-Fold Planetary Strength + Ishta/Kashta Bala."""

    planet: str
    sthana_bala: float
    dig_bala: float
    kala_bala: float
    cheshta_bala: float
    naisargika_bala: float
    drik_bala: float
    total_virupas: float
    total_rupas: float
    required_rupas: float
    is_strong: bool
    ishta_bala: float
    kashta_bala: float


class UpagrahaPosition(BaseModel):
    """BPHS Ch. 3 & 25 Non-Luminous Sub-Planet (Dhuma..Gulika, Pranapada)."""

    name: str
    longitude: float = Field(ge=0.0, lt=360.0)
    sign_index: int = Field(ge=1, le=12)
    sign_name: str
    whole_sign_house: int = Field(ge=1, le=12)
    formatted_degree: str


class BhavaPadaItem(BaseModel):
    """BPHS Ch. 29-30 Arudha Pada (AL, A2..A12, Upapada UL)."""

    house_number: int = Field(ge=1, le=12)
    code: str
    sign_index: int = Field(ge=1, le=12)
    sign_name: str
    pada_house_from_lagna: int = Field(ge=1, le=12)


class CharaKarakaItem(BaseModel):
    """BPHS Ch. 32 Jaimini/Parashari Chara Karaka (AK..DK)."""

    karaka_code: str
    karaka_name: str
    planet: str
    degree_in_sign: float
    navamsa_sign_index: int = Field(ge=1, le=12)
    navamsa_sign_name: str


class PlanetAvasthaState(BaseModel):
    """BPHS Ch. 45 Planetary States (Baladi, Jagradadi, Deeptadi, Lajjitadi, Sayanadi)."""

    planet: str
    baladi: str
    jagradadi: str
    deeptadi: str
    lajjitadi: list[str] = Field(default_factory=list)
    sayanadi: str


class BhavaLordPlacement(BaseModel):
    """BPHS Ch. 24 Mapping of each Bhava Lord (1..12) to its occupied House."""

    lord_house: int = Field(ge=1, le=12)
    lord_planet: str
    placed_house: int = Field(ge=1, le=12)
    placed_sign_name: str
    dignity: str


class LagnaFunctionalProfile(BaseModel):
    """BPHS Ch. 34 Ascendant-specific Yogakarakas, Benefics, Malefics, and Marakas."""

    lagna_sign: str
    yogakarakas: list[str] = Field(default_factory=list)
    functional_benefics: list[str] = Field(default_factory=list)
    functional_malefics: list[str] = Field(default_factory=list)
    maraka_planets: list[str] = Field(default_factory=list)


class BPHSExtendedData(BaseModel):
    """Complete deterministic BPHS Vol. 1 astronomical & rule-ready parameters."""

    shodashvarga: dict[str, VargaPlanetPlacement]
    vimsopaka_bala: dict[str, VimsopakaStrength]
    shadbala: dict[str, ShadbalaResult]
    upagrahas: dict[str, UpagrahaPosition]
    bhava_padas: list[BhavaPadaItem]
    chara_karakas: list[CharaKarakaItem]
    karakamsa_sign_index: int = Field(ge=1, le=12)
    karakamsa_sign_name: str
    avasthas: dict[str, PlanetAvasthaState]
    bhava_lord_placements: list[BhavaLordPlacement]
    lagna_functional_profile: LagnaFunctionalProfile


class BPHSRuleMatch(BaseModel):
    """Single BPHS book shloka/commentary matched deterministically from PostgreSQL."""

    rule_code: str
    chapter_number: int
    shloka_range: str
    page_number: int
    rule_category: str
    title: str
    match_reason: str
    shloka_text: str
    commentary_notes: str


class BPHSMatchedDossier(BaseModel):
    """Complete zero-LLM-cost BPHS Vol. 1 report dossier assembled from PostgreSQL."""

    lagna_and_functional_nature: list[BPHSRuleMatch] = Field(default_factory=list)
    bhava_lord_effects: list[BPHSRuleMatch] = Field(default_factory=list)
    house_by_house_effects: list[BPHSRuleMatch] = Field(default_factory=list)
    active_yogas_and_doshas: list[BPHSRuleMatch] = Field(default_factory=list)
    planetary_avasthas: list[BPHSRuleMatch] = Field(default_factory=list)
    karakamsa_and_padas: list[BPHSRuleMatch] = Field(default_factory=list)
    upagraha_effects: list[BPHSRuleMatch] = Field(default_factory=list)
    strength_and_longevity_principles: list[BPHSRuleMatch] = Field(default_factory=list)
    total_rules_matched: int = 0


class RawKundliData(BaseModel):
    """Complete deterministic output of Swiss Ephemeris Kundli Engine."""

    ayanamsa_type: Literal["LAHIRI"] = "LAHIRI"
    ayanamsa_value: float
    julian_day_ut: float
    birth_datetime_local: str
    birth_datetime_utc: str
    latitude: float
    longitude: float
    timezone_offset: float
    ephemeris_mode: Literal["SWIEPH", "MOSEPH"]
    ascendant: PlanetPosition
    planets: dict[str, PlanetPosition]
    d1_chart: ChartData
    d9_chart: ChartData
    bhava_chalit_chart: ChartData
    vimshottari_dasha: DashaTimeline
    yogas: list[YogaDetectionResult]
    bphs_extended: BPHSExtendedData | None = None


# ---------------------------------------------------------------------------
# Deterministic Numerology Engine Schemas
# ---------------------------------------------------------------------------


class LoShuCell(BaseModel):
    """Single cell (1-9) inside the 3x3 Lo Shu Grid."""

    number: int = Field(ge=1, le=9)
    count: int = Field(ge=0)
    is_present: bool
    planet_ruler: str


class LoShuPlane(BaseModel):
    """Named horizontal, vertical, or diagonal plane in the Lo Shu Grid."""

    code: str
    name: str
    numbers: list[int] = Field(min_length=3, max_length=3)
    is_active: bool
    completion_ratio: float = Field(ge=0.0, le=1.0)


class RawNumerologyData(BaseModel):
    """Complete deterministic Pythagorean, Chaldean, and Lo Shu calculation output."""

    full_name: str
    dob: date
    mulank: int = Field(ge=1, le=9)
    bhagyank: int = Field(ge=1, le=9)
    kua_number: int = Field(ge=1, le=9)
    life_path_number: int
    pythagorean_expression: int
    pythagorean_soul_urge: int
    pythagorean_personality: int
    chaldean_name_number: int
    chaldean_compound_number: int
    personal_year: int = Field(ge=1, le=9)
    loshu_matrix: list[list[int]] = Field(min_length=3, max_length=3)
    loshu_cells: dict[str, LoShuCell]
    present_numbers: list[int]
    repeating_numbers: dict[str, int]
    missing_numbers: list[int]
    planes: list[LoShuPlane]


# ---------------------------------------------------------------------------
# Strict AI Structured JSON Output Schemas (Keys always English, Values en/hi)
# ---------------------------------------------------------------------------


class RemedyItem(BaseModel):
    """Practical, traditional, non-fearmongering Vedic/Numerology remedy."""

    category: Literal["mantra", "charity", "lifestyle", "meditation", "gemstone_caution"]
    title: str
    instruction: str
    recommended_day: str | None = None


class KundliAIInterpretation(BaseModel):
    """Structured Gemini output for full Kundli synthesis."""

    executive_summary: str
    core_personality_and_lagna: str
    career_and_financial_growth: str
    marriage_and_relationships: str
    health_tendencies: str
    active_dasha_forecast: str
    yoga_and_dosha_insights: list[str] = Field(default_factory=list)
    traditional_vedic_remedies: list[RemedyItem] = Field(min_length=1)


class LineReading(BaseModel):
    """Structured analysis of a single palm line."""

    line_name: str
    visibility: Literal["deep_clear", "moderate", "faint", "broken", "chained", "absent"]
    shape_and_length: str
    interpretation: str


class MountReading(BaseModel):
    """Structured analysis of a palmar mount."""

    mount_name: Literal[
        "Jupiter",
        "Saturn",
        "Apollo",
        "Mercury",
        "Upper Mars",
        "Lower Mars",
        "Venus",
        "Moon",
    ]
    prominence: Literal["well_developed", "balanced", "flat", "over_developed"]
    special_markings: str
    interpretation: str


class FingerRatioAnalysis(BaseModel):
    """Hand shape and finger proportion insights."""

    index_vs_ring_ratio: str
    thumb_flexibility_and_will: str
    finger_setting_summary: str


class PalmistryAIReading(BaseModel):
    """Structured Gemini Vision output including mandatory quality gate."""

    is_valid_palm: bool
    rejection_reason: str | None = None
    image_quality_score: float = Field(ge=0.0, le=1.0)
    hand_element_type: Literal["Earth", "Air", "Fire", "Water", "Unknown"]
    finger_ratios: FingerRatioAnalysis | None = None
    major_lines: list[LineReading] = Field(default_factory=list)
    minor_lines: list[LineReading] = Field(default_factory=list)
    mounts: list[MountReading] = Field(default_factory=list)
    overall_summary: str | None = None
    guidance_remedies: list[RemedyItem] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_quality_gate(self) -> PalmistryAIReading:
        if not self.is_valid_palm and not self.rejection_reason:
            raise ValueError(
                "rejection_reason must be provided when is_valid_palm is False."
            )
        return self


class LoShuPlaneReading(BaseModel):
    """AI interpretation for a specific Lo Shu plane."""

    plane_code: str
    plane_name: str
    status_summary: str
    practical_advice: str


class NumerologyAIReading(BaseModel):
    """Structured AI interpretation for Lo Shu Grid, Chaldean/Pythagorean, and Personal Year."""

    core_number_synthesis: str
    name_vibration_analysis: str
    loshu_plane_insights: list[LoShuPlaneReading] = Field(default_factory=list)
    missing_number_remedies: list[RemedyItem] = Field(default_factory=list)
    personal_year_forecast: str
    lucky_colors_and_days: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Report Endpoint Schemas
# ---------------------------------------------------------------------------


class KundliGenerateRequest(BaseModel):
    """Request to compute deterministic Kundli and generate Gemini interpretation."""

    profile_id: uuid.UUID
    language: LanguageCode | None = None
    force_regenerate: bool = False


class KundliReportRead(ORMBaseSchema):
    """Persisted Kundli report payload returned to Mobile and Web clients."""

    id: uuid.UUID
    profile_id: uuid.UUID
    raw_astronomical_json: RawKundliData
    ai_interpretation_json: KundliAIInterpretation
    language: LanguageCode
    ai_provider: str | None = None
    ai_model: str | None = None
    created_at: datetime


class PalmistryReportRead(ORMBaseSchema):
    """Persisted Palmistry report payload."""

    id: uuid.UUID
    user_id: uuid.UUID
    image_storage_url: str
    dominant_hand: DominantHand
    image_quality_score: float
    ai_reading_json: PalmistryAIReading
    language: LanguageCode
    ai_provider: str | None = None
    ai_model: str | None = None
    created_at: datetime


class NumerologyGenerateRequest(BaseModel):
    """Request to compute deterministic Numerology and generate interpretation."""

    profile_id: uuid.UUID
    gender: GenderType = GenderType.MALE
    language: LanguageCode | None = None
    force_regenerate: bool = False


class NumerologyReportRead(ORMBaseSchema):
    """Persisted Numerology report payload."""

    id: uuid.UUID
    profile_id: uuid.UUID
    raw_numbers_json: RawNumerologyData
    ai_reading_json: NumerologyAIReading
    language: LanguageCode
    ai_provider: str | None = None
    ai_model: str | None = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Chat & Credit Transaction Schemas
# ---------------------------------------------------------------------------


class ChatSessionCreate(BaseModel):
    """Create a contextual AI Astrologer session bound to an existing report."""

    report_type: ReportType
    kundli_report_id: uuid.UUID | None = None
    palmistry_report_id: uuid.UUID | None = None
    numerology_report_id: uuid.UUID | None = None
    title: str | None = Field(default=None, max_length=200)
    language: LanguageCode | None = None


class ChatMessageCreate(BaseModel):
    """User message sent to the AI Astrologer chat endpoint."""

    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def strip_blank_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message content cannot be empty.")
        return cleaned


class ChatMessageRead(ORMBaseSchema):
    """Persisted chat message item."""

    id: uuid.UUID
    session_id: uuid.UUID
    role: ChatRole
    content: str
    provider_used: str | None = None
    model_used: str | None = None
    credits_charged: int
    latency_ms: int | None = None
    created_at: datetime


class ChatSessionRead(ORMBaseSchema):
    """Chat session header with optional message history."""

    id: uuid.UUID
    user_id: uuid.UUID
    report_type: ReportType
    kundli_report_id: uuid.UUID | None = None
    palmistry_report_id: uuid.UUID | None = None
    numerology_report_id: uuid.UUID | None = None
    title: str
    language: LanguageCode
    created_at: datetime
    updated_at: datetime
    messages: list[ChatMessageRead] = Field(default_factory=list)


class TransactionCreateOrderRequest(BaseModel):
    """Create a Razorpay order for purchasing a credit pack."""

    pack_id: Literal["starter_15", "seeker_50", "master_150"]
    currency: Literal["INR", "USD"] = "INR"


class TransactionOrderResponse(BaseModel):
    """Gateway order parameters returned to Flutter/Web checkout."""

    transaction_id: uuid.UUID
    gateway: PaymentGateway
    gateway_order_id: str
    amount: Decimal
    currency: str
    credits_added: int
    razorpay_key_id: str | None = None


class RazorpayVerifyRequest(BaseModel):
    """Signature verification payload after Razorpay checkout completion."""

    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class RevenueCatWebhookPayload(BaseModel):
    """Normalized RevenueCat webhook payload for mobile IAP credit fulfillment."""

    event: dict[str, Any]


class TransactionRead(ORMBaseSchema):
    """Ledger transaction entry."""

    id: uuid.UUID
    user_id: uuid.UUID
    gateway: PaymentGateway
    amount: Decimal
    currency: str
    credits_added: int
    status: TransactionStatus
    gateway_order_id: str
    gateway_payment_id: str | None = None
    created_at: datetime
