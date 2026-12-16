"""Resilient Gemini AI Orchestrator supporting Vertex AI Service Account JSON auth."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

from google import genai
from google.genai import types as genai_types
from google.oauth2 import service_account
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.models import DominantHand, LanguageCode
from app.schemas import (
    KundliAIInterpretation,
    NumerologyAIReading,
    PalmistryAIReading,
    RawKundliData,
    RawNumerologyData,
)

logger = logging.getLogger(__name__)

SchemaT = TypeVar("SchemaT", bound=BaseModel)

VERTEX_SCOPES = ("https://www.googleapis.com/auth/cloud-platform",)


class AIOrchestrationError(Exception):
    """Raised when Gemini orchestration fails across primary and fallback models."""


@dataclass(frozen=True)
class StructuredAIResult:
    """Wrapper holding validated structured output and provider telemetry."""

    data: Any
    provider: str
    model: str
    latency_ms: int


@dataclass(frozen=True)
class StreamTokenEvent:
    """Streaming chunk emitted during follow-up Q&A chat."""

    token: str
    provider: str
    model: str


def _language_instruction(language: LanguageCode) -> str:
    if language == LanguageCode.HI:
        return (
            "LANGUAGE REQUIREMENT: Output EVERY natural-language value strictly in "
            "pure, natural Hindi written in Devanagari script (हिन्दी देवनागरी). "
            "Do NOT translate JSON keys; keep every JSON key strictly in English "
            "matching the required schema."
        )
    return (
        "LANGUAGE REQUIREMENT: Output EVERY natural-language value in clear, warm, "
        "articulate English while keeping every JSON key strictly in English."
    )


def build_gemini_client(settings: Settings | None = None) -> genai.Client | None:
    """Initialize Gemini client from GCP Service Account JSON (Vertex AI) or API key."""
    cfg = settings or get_settings()

    candidate_paths: list[Path] = []
    if cfg.GEMINI_SERVICE_ACCOUNT_JSON_PATH:
        candidate_paths.append(Path(cfg.GEMINI_SERVICE_ACCOUNT_JSON_PATH))
    env_gac = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if env_gac:
        candidate_paths.append(Path(env_gac))
    # Convenience default path inside backend/secrets/
    backend_root = Path(__file__).resolve().parents[2]
    candidate_paths.append(backend_root / "secrets" / "gemini-service-account.json")

    for raw_path in candidate_paths:
        resolved = raw_path if raw_path.is_absolute() else (backend_root / raw_path)
        if resolved.is_file():
            creds = service_account.Credentials.from_service_account_file(
                str(resolved),
                scopes=list(VERTEX_SCOPES),
            )
            project_id = cfg.GEMINI_VERTEX_PROJECT_ID or creds.project_id
            if not project_id:
                raise AIOrchestrationError(
                    f"Service account JSON {resolved} is missing 'project_id'."
                )
            return genai.Client(
                vertexai=True,
                credentials=creds,
                project=project_id,
                location=cfg.GEMINI_VERTEX_LOCATION,
            )

    if cfg.GEMINI_API_KEY:
        return genai.Client(api_key=cfg.GEMINI_API_KEY)

    return None


class AIOrchestrator:
    """Gemini-powered AI Router (Vertex AI Service Account JSON) with model-level failover."""

    def __init__(self) -> None:
        settings = get_settings()
        self._settings = settings
        self._gemini_client = build_gemini_client(settings)

    # -----------------------------------------------------------------------
    # 1. Long-Context Full Kundli Generation (Gemini Pro -> Gemini Flash)
    # -----------------------------------------------------------------------

    async def interpret_kundli(
        self,
        raw_kundli: RawKundliData,
        profile_name: str,
        language: LanguageCode,
    ) -> StructuredAIResult:
        """Interpret deterministic Swiss Ephemeris JSON using Gemini Structured Outputs."""
        system_prompt = (
            "You are an erudite, traditional yet practical Vedic Jyotish scholar "
            "(Parashari & Nakshatra specialist). You NEVER recalculate planetary positions; "
            "you strictly interpret the deterministic Swiss Ephemeris JSON provided.\n"
            "Rules:\n"
            "1. Explicitly cite exact planetary degrees, Rashi placements, Nakshatra/Pada, "
            "house lordships, D9 Navamsa strength, and active Mahadasha/Antardasha/Pratyantardasha.\n"
            "2. Analyze all required life pillars: Core Personality & Lagna, Career & Financial Growth, "
            "Marriage & Relationships, Health Tendencies, and Active Dasha Forecast.\n"
            "3. Provide Traditional Vedic Remedies (Mantras, Charity, Lifestyle, Meditation) that are "
            "uplifting, ethical, and completely free of fear-mongering or fatalism.\n"
            f"{_language_instruction(language)}"
        )

        compact_chart_payload = self._compact_kundli_for_prompt(raw_kundli)
        user_prompt = (
            f"Native Profile Name: {profile_name}\n"
            f"Deterministic Lahiri Astronomical JSON:\n"
            f"{json.dumps(compact_chart_payload, ensure_ascii=False)}"
        )

        return await self._run_structured_gemini_with_fallback(
            primary_model=self._settings.GEMINI_MODEL_KUNDLI,
            fallback_model=self._settings.GEMINI_MODEL_CHAT,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_cls=KundliAIInterpretation,
        )

    # -----------------------------------------------------------------------
    # 2. Multimodal Palmistry Vision (Gemini Flash -> Gemini Pro)
    # -----------------------------------------------------------------------

    async def analyze_palmistry(
        self,
        image_bytes: bytes,
        mime_type: str,
        dominant_hand: DominantHand,
        language: LanguageCode,
    ) -> StructuredAIResult:
        """Run Gemini Vision palm quality gate + comprehensive Samudrika Shastra analysis."""
        if self._gemini_client is None:
            raise AIOrchestrationError(
                "Gemini Service Account JSON is not configured. Place your JSON file at "
                "backend/secrets/gemini-service-account.json or set GEMINI_SERVICE_ACCOUNT_JSON_PATH."
            )

        system_prompt = (
            "You are a master Samudrika Shastra and Western Chirognomy palmist.\n"
            "STEP 1 (MANDATORY QUALITY GATE): Inspect the uploaded image first.\n"
            "- Set is_valid_palm=false and provide a clear rejection_reason if the image is "
            "not a human palm, is too blurry/out of focus, overly dark/washed out, or major palm lines "
            "are cropped/occluded. Set image_quality_score between 0.0 and 1.0.\n"
            "STEP 2 (IF is_valid_palm=true):\n"
            "- Identify hand_element_type (Earth, Air, Fire, or Water).\n"
            "- Analyze finger_ratios (index vs ring finger length, thumb flexibility/will, finger setting).\n"
            "- Analyze major_lines: Heart Line, Head Line, Life Line, Fate Line.\n"
            "- Analyze minor_lines: Sun/Apollo Line, Marriage/Union Lines.\n"
            "- Analyze ALL 8 Mounts by exact mount_name: Jupiter, Saturn, Apollo, Mercury, "
            "Upper Mars, Lower Mars, Venus, Moon.\n"
            "- Provide an uplifting overall_summary and practical guidance_remedies (no fear-mongering).\n"
            f"{_language_instruction(language)}"
        )
        user_prompt = (
            f"Analyze this palm photograph. The user indicated their dominant/active hand is: "
            f"{dominant_hand.value}. Return strictly valid JSON matching the schema."
        )

        start = time.perf_counter()
        models_to_try = [
            self._settings.GEMINI_MODEL_PALMISTRY,
            self._settings.GEMINI_MODEL_KUNDLI,
        ]
        last_exc: Exception | None = None

        for model_name in models_to_try:
            try:
                response = await asyncio.wait_for(
                    self._gemini_client.aio.models.generate_content(
                        model=model_name,
                        contents=[
                            genai_types.Part.from_bytes(
                                data=image_bytes,
                                mime_type=mime_type,
                            ),
                            user_prompt,
                        ],
                        config=genai_types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            response_mime_type="application/json",
                            response_schema=PalmistryAIReading,
                            temperature=0.3,
                        ),
                    ),
                    timeout=self._settings.AI_REQUEST_TIMEOUT_SECONDS,
                )
                parsed = self._parse_structured_response(
                    response.text or "", PalmistryAIReading
                )
                latency_ms = int((time.perf_counter() - start) * 1000)
                return StructuredAIResult(
                    data=parsed,
                    provider="gemini",
                    model=model_name,
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini Vision (%s) failed: %s", model_name, exc)

        raise AIOrchestrationError(
            f"Gemini Vision palmistry failed across models: {last_exc}"
        ) from last_exc

    # -----------------------------------------------------------------------
    # 3. Numerology Interpretation (Gemini Pro -> Gemini Flash)
    # -----------------------------------------------------------------------

    async def interpret_numerology(
        self,
        raw_numbers: RawNumerologyData,
        language: LanguageCode,
    ) -> StructuredAIResult:
        """Interpret deterministic Lo Shu Grid, Chaldean & Pythagorean calculations."""
        system_prompt = (
            "You are an expert Vedic Lo Shu Grid, Chaldean, and Pythagorean Numerologist.\n"
            "Interpret ONLY the deterministic calculations provided in the JSON.\n"
            "Cover: Mulank-Bhagyank synergy, Chaldean compound vs Pythagorean name vibration, "
            "each of the 8 Lo Shu planes (especially Raj Yog 4-5-6 and Business 2-5-8), "
            "practical non-superstitious remedies for missing numbers, and the active Personal Year cycle.\n"
            f"{_language_instruction(language)}"
        )
        user_prompt = (
            "Deterministic Numerology JSON:\n"
            f"{raw_numbers.model_dump_json()}"
        )
        return await self._run_structured_gemini_with_fallback(
            primary_model=self._settings.GEMINI_MODEL_KUNDLI,
            fallback_model=self._settings.GEMINI_MODEL_CHAT,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_cls=NumerologyAIReading,
        )

    # -----------------------------------------------------------------------
    # 4. Interactive Follow-Up Q&A Chat (Gemini Flash -> Gemini Pro fallback)
    # -----------------------------------------------------------------------

    async def stream_followup_chat(
        self,
        context_summary: dict[str, Any],
        history: list[dict[str, str]],
        user_message: str,
        language: LanguageCode,
    ) -> AsyncGenerator[StreamTokenEvent, None]:
        """Stream follow-up astrology answers via Gemini with automatic model failover."""
        if self._gemini_client is None:
            raise AIOrchestrationError(
                "Gemini Service Account JSON is not configured for chat."
            )

        system_prompt = (
            "You are AstroAI's senior Vedic Jyotish, Palmistry, and Numerology guide.\n"
            "Answer the user's question concisely, compassionately, and concretely by grounding "
            "your insights in their verified deterministic chart/reading context below.\n"
            "Never invent planetary positions or numbers that contradict the context JSON. "
            "Never use fear-mongering.\n"
            f"{_language_instruction(language)}\n\n"
            "USER SAVED REPORT CONTEXT (JSON):\n"
            f"{json.dumps(context_summary, ensure_ascii=False)}"
        )

        conversation_text = "\n".join(
            f"{msg['role'].upper()}: {msg['content']}"
            for msg in history[-12:]
        )
        prompt = (
            f"Recent Conversation:\n{conversation_text}\n\n"
            f"USER: {user_message}\nASSISTANT:"
        )

        models_to_try = [
            self._settings.GEMINI_MODEL_CHAT,
            self._settings.GEMINI_MODEL_CHAT_FALLBACK,
        ]
        last_exc: Exception | None = None

        for model_name in models_to_try:
            try:
                stream_resp = await self._gemini_client.aio.models.generate_content_stream(
                    model=model_name,
                    contents=prompt,
                    config=genai_types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.5,
                        max_output_tokens=1100,
                    ),
                )
                emitted = False
                async for chunk in stream_resp:
                    text_part = getattr(chunk, "text", None)
                    if text_part:
                        emitted = True
                        yield StreamTokenEvent(
                            token=text_part,
                            provider="gemini",
                            model=model_name,
                        )
                if emitted:
                    return
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini chat stream (%s) failed: %s", model_name, exc)

        raise AIOrchestrationError(
            f"Gemini chat streaming failed across models: {last_exc}"
        ) from last_exc

    # -----------------------------------------------------------------------
    # Context Compression & Structured Output Helpers
    # -----------------------------------------------------------------------

    @staticmethod
    def _compact_kundli_for_prompt(raw: RawKundliData) -> dict[str, Any]:
        """Keep full precision while omitting 120-year Pratyantardasha bulk for prompt efficiency."""
        return {
            "ayanamsa": f"{raw.ayanamsa_type} ({raw.ayanamsa_value:.4f}°)",
            "birth_datetime_local": raw.birth_datetime_local,
            "coordinates": {"lat": raw.latitude, "lon": raw.longitude},
            "ascendant": {
                "sign": raw.ascendant.sign_name,
                "degree": raw.ascendant.formatted_degree,
                "nakshatra": f"{raw.ascendant.nakshatra.name} Pada {raw.ascendant.nakshatra.pada}",
                "d9_sign": raw.ascendant.navamsa_sign_name,
            },
            "planets": {
                name: {
                    "sign": p.sign_name,
                    "degree": p.formatted_degree,
                    "house_d1": p.whole_sign_house,
                    "house_bhava": p.bhava_chalit_house,
                    "d9_sign": p.navamsa_sign_name,
                    "d9_house": p.navamsa_house,
                    "nakshatra": f"{p.nakshatra.name} (Pada {p.nakshatra.pada}, Lord {p.nakshatra.lord})",
                    "retrograde": p.is_retrograde,
                    "combust": p.is_combust,
                    "dignity": p.dignity,
                }
                for name, p in raw.planets.items()
            },
            "active_dasha": raw.vimshottari_dasha.current_active.model_dump(mode="json"),
            "mahadasha_sequence": [
                {
                    "planet": m.planet,
                    "start": str(m.start_date),
                    "end": str(m.end_date),
                    "years": m.years,
                }
                for m in raw.vimshottari_dasha.mahadashas
            ],
            "yogas": [
                {
                    "name": y.name,
                    "category": y.category,
                    "present": y.is_present,
                    "severity": y.severity,
                    "details": y.details,
                }
                for y in raw.yogas
            ],
        }

    @classmethod
    def build_compressed_chat_context(
        cls,
        kundli_raw: dict[str, Any] | None = None,
        kundli_ai: dict[str, Any] | None = None,
        palmistry_ai: dict[str, Any] | None = None,
        numerology_raw: dict[str, Any] | None = None,
        numerology_ai: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build a compact report summary dict stored on chat_sessions.context_summary_json."""
        summary: dict[str, Any] = {}
        if kundli_raw:
            parsed_raw = RawKundliData.model_validate(kundli_raw)
            summary["kundli_chart"] = cls._compact_kundli_for_prompt(parsed_raw)
        if kundli_ai:
            summary["kundli_executive_summary"] = kundli_ai.get("executive_summary")
        if palmistry_ai:
            summary["palmistry"] = {
                "hand_element_type": palmistry_ai.get("hand_element_type"),
                "major_lines": palmistry_ai.get("major_lines", []),
                "mounts": palmistry_ai.get("mounts", []),
                "overall_summary": palmistry_ai.get("overall_summary"),
            }
        if numerology_raw:
            summary["numerology_numbers"] = {
                "mulank": numerology_raw.get("mulank"),
                "bhagyank": numerology_raw.get("bhagyank"),
                "kua_number": numerology_raw.get("kua_number"),
                "life_path_number": numerology_raw.get("life_path_number"),
                "chaldean_compound_number": numerology_raw.get("chaldean_compound_number"),
                "personal_year": numerology_raw.get("personal_year"),
                "present_numbers": numerology_raw.get("present_numbers"),
                "missing_numbers": numerology_raw.get("missing_numbers"),
                "active_planes": [
                    p["name"]
                    for p in numerology_raw.get("planes", [])
                    if p.get("is_active")
                ],
            }
        if numerology_ai:
            summary["numerology_summary"] = numerology_ai.get("core_number_synthesis")
        return summary

    async def _run_structured_gemini_with_fallback(
        self,
        primary_model: str,
        fallback_model: str,
        system_prompt: str,
        user_prompt: str,
        schema_cls: type[SchemaT],
    ) -> StructuredAIResult:
        if self._gemini_client is None:
            raise AIOrchestrationError(
                "Gemini Service Account JSON is not configured. Place your JSON file at "
                "backend/secrets/gemini-service-account.json or set GEMINI_SERVICE_ACCOUNT_JSON_PATH."
            )

        start = time.perf_counter()
        last_exc: Exception | None = None

        for model_name in (primary_model, fallback_model):
            try:
                response = await asyncio.wait_for(
                    self._gemini_client.aio.models.generate_content(
                        model=model_name,
                        contents=user_prompt,
                        config=genai_types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            response_mime_type="application/json",
                            response_schema=schema_cls,
                            temperature=0.35,
                        ),
                    ),
                    timeout=self._settings.AI_REQUEST_TIMEOUT_SECONDS,
                )
                parsed = self._parse_structured_response(
                    response.text or "", schema_cls
                )
                latency_ms = int((time.perf_counter() - start) * 1000)
                return StructuredAIResult(
                    data=parsed,
                    provider="gemini",
                    model=model_name,
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini structured (%s) failed: %s", model_name, exc)

        raise AIOrchestrationError(
            f"Gemini structured generation failed: {last_exc}"
        ) from last_exc

    @staticmethod
    def _parse_structured_response(raw_text: str, schema_cls: type[SchemaT]) -> SchemaT:
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()
        return schema_cls.model_validate_json(cleaned)
