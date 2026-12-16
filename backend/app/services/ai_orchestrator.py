"""Resilient Dual-AI Orchestrator routing between Google Gemini and OpenAI GPT."""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import time
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Any, TypeVar

from google import genai
from google.genai import types as genai_types
from openai import AsyncOpenAI
from pydantic import BaseModel

from app.core.config import get_settings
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


class AIOrchestrationError(Exception):
    """Raised when both primary and fallback AI providers fail."""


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


class AIOrchestrator:
    """Dual-AI Router: Gemini for Multimodal/Long-Context JSON; GPT for Fast Chat (+fallback)."""

    def __init__(self) -> None:
        settings = get_settings()
        self._settings = settings
        self._gemini_client = (
            genai.Client(api_key=settings.GEMINI_API_KEY)
            if settings.GEMINI_API_KEY
            else None
        )
        self._openai_client = (
            AsyncOpenAI(
                api_key=settings.OPENAI_API_KEY,
                timeout=settings.AI_REQUEST_TIMEOUT_SECONDS,
            )
            if settings.OPENAI_API_KEY
            else None
        )

    # -----------------------------------------------------------------------
    # 1. Long-Context Full Kundli Generation (Gemini Primary -> GPT Fallback)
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

        return await self._run_structured_gemini_with_openai_fallback(
            gemini_model=self._settings.GEMINI_MODEL_KUNDLI,
            openai_model=self._settings.OPENAI_MODEL_STRUCTURED_FALLBACK,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_cls=KundliAIInterpretation,
        )

    # -----------------------------------------------------------------------
    # 2. Multimodal Palmistry Vision (Gemini Vision Primary -> GPT-4o Fallback)
    # -----------------------------------------------------------------------

    async def analyze_palmistry(
        self,
        image_bytes: bytes,
        mime_type: str,
        dominant_hand: DominantHand,
        language: LanguageCode,
    ) -> StructuredAIResult:
        """Run Gemini Vision palm quality gate + comprehensive Samudrika Shastra analysis."""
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
        if self._gemini_client is not None:
            try:
                response = await asyncio.wait_for(
                    self._gemini_client.aio.models.generate_content(
                        model=self._settings.GEMINI_MODEL_PALMISTRY,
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
                    model=self._settings.GEMINI_MODEL_PALMISTRY,
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                logger.warning(
                    "Gemini Vision palmistry failed (%s); attempting OpenAI fallback.",
                    exc,
                )

        if self._openai_client is not None:
            try:
                b64_img = base64.b64encode(image_bytes).decode("ascii")
                completion = await self._openai_client.beta.chat.completions.parse(
                    model=self._settings.OPENAI_MODEL_STRUCTURED_FALLBACK,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": user_prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:{mime_type};base64,{b64_img}"
                                    },
                                },
                            ],
                        },
                    ],
                    response_format=PalmistryAIReading,
                    temperature=0.3,
                )
                parsed_obj = completion.choices[0].message.parsed
                if parsed_obj is None:
                    raise ValueError("OpenAI returned empty parsed palmistry output.")
                latency_ms = int((time.perf_counter() - start) * 1000)
                return StructuredAIResult(
                    data=parsed_obj,
                    provider="openai",
                    model=self._settings.OPENAI_MODEL_STRUCTURED_FALLBACK,
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                logger.error("OpenAI Vision palmistry fallback failed: %s", exc)
                raise AIOrchestrationError(
                    "Both Gemini and OpenAI failed to analyze the palm image."
                ) from exc

        raise AIOrchestrationError("No AI provider API keys configured for palmistry.")

    # -----------------------------------------------------------------------
    # 3. Numerology Interpretation (Gemini Primary -> GPT Fallback)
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
        return await self._run_structured_gemini_with_openai_fallback(
            gemini_model=self._settings.GEMINI_MODEL_KUNDLI,
            openai_model=self._settings.OPENAI_MODEL_STRUCTURED_FALLBACK,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_cls=NumerologyAIReading,
        )

    # -----------------------------------------------------------------------
    # 4. Interactive Follow-Up Q&A Chat (OpenAI GPT Primary -> Gemini Fallback)
    # -----------------------------------------------------------------------

    async def stream_followup_chat(
        self,
        context_summary: dict[str, Any],
        history: list[dict[str, str]],
        user_message: str,
        language: LanguageCode,
    ) -> AsyncGenerator[StreamTokenEvent, None]:
        """Stream follow-up astrology answers via OpenAI GPT with automatic Gemini fallback."""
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

        # Primary: OpenAI GPT Streaming
        if self._openai_client is not None:
            try:
                messages: list[dict[str, str]] = [
                    {"role": "system", "content": system_prompt},
                    *history[-12:],
                    {"role": "user", "content": user_message},
                ]
                stream = await self._openai_client.chat.completions.create(
                    model=self._settings.OPENAI_MODEL_CHAT,
                    messages=messages,  # type: ignore[arg-type]
                    stream=True,
                    temperature=0.5,
                    max_tokens=1100,
                )
                emitted_any = False
                async for chunk in stream:
                    delta = chunk.choices[0].delta.content if chunk.choices else None
                    if delta:
                        emitted_any = True
                        yield StreamTokenEvent(
                            token=delta,
                            provider="openai",
                            model=self._settings.OPENAI_MODEL_CHAT,
                        )
                if emitted_any:
                    return
            except Exception as exc:
                logger.warning(
                    "OpenAI chat stream failed (%s); failing over to Gemini.", exc
                )

        # Fallback: Gemini Streaming
        if self._gemini_client is not None:
            try:
                conversation_text = "\n".join(
                    f"{msg['role'].upper()}: {msg['content']}"
                    for msg in history[-12:]
                )
                prompt = (
                    f"Recent Conversation:\n{conversation_text}\n\n"
                    f"USER: {user_message}\nASSISTANT:"
                )
                stream_resp = await self._gemini_client.aio.models.generate_content_stream(
                    model=self._settings.GEMINI_MODEL_CHAT_FALLBACK,
                    contents=prompt,
                    config=genai_types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.5,
                        max_output_tokens=1100,
                    ),
                )
                emitted_gemini = False
                async for chunk in stream_resp:
                    text_part = getattr(chunk, "text", None)
                    if text_part:
                        emitted_gemini = True
                        yield StreamTokenEvent(
                            token=text_part,
                            provider="gemini",
                            model=self._settings.GEMINI_MODEL_CHAT_FALLBACK,
                        )
                if emitted_gemini:
                    return
            except Exception as exc:
                logger.error("Gemini fallback chat stream failed: %s", exc)
                raise AIOrchestrationError(
                    "Both OpenAI and Gemini chat providers failed."
                ) from exc

        raise AIOrchestrationError("No AI provider API keys configured for chat.")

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

    async def _run_structured_gemini_with_openai_fallback(
        self,
        gemini_model: str,
        openai_model: str,
        system_prompt: str,
        user_prompt: str,
        schema_cls: type[SchemaT],
    ) -> StructuredAIResult:
        start = time.perf_counter()

        if self._gemini_client is not None:
            try:
                response = await asyncio.wait_for(
                    self._gemini_client.aio.models.generate_content(
                        model=gemini_model,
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
                    model=gemini_model,
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                logger.warning(
                    "Gemini structured generation failed (%s); falling back to OpenAI.",
                    exc,
                )

        if self._openai_client is not None:
            try:
                completion = await self._openai_client.beta.chat.completions.parse(
                    model=openai_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format=schema_cls,
                    temperature=0.35,
                )
                parsed_obj = completion.choices[0].message.parsed
                if parsed_obj is None:
                    raise ValueError("OpenAI returned empty structured output.")
                latency_ms = int((time.perf_counter() - start) * 1000)
                return StructuredAIResult(
                    data=parsed_obj,
                    provider="openai",
                    model=openai_model,
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                logger.error("OpenAI structured fallback failed: %s", exc)
                raise AIOrchestrationError(
                    "Both Gemini and OpenAI failed to generate structured output."
                ) from exc

        raise AIOrchestrationError("No AI provider API keys configured.")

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
