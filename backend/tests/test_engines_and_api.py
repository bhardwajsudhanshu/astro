"""Deterministic engine and FastAPI contract tests for AstroAI backend."""

from __future__ import annotations

import json
from datetime import date, time
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.database import AsyncSessionLocal, engine
from app.main import app
from app.models import Base, GenderType
from app.services.ai_orchestrator import build_gemini_client
from app.services.astro_engine import AstroEngine
from app.services.bphs_matcher import BPHSMatcherService
from app.services.kundli_pdf_service import KundliPdfService
from app.services.numerology_engine import NumerologyEngine


def test_sqlalchemy_models_register_all_tables() -> None:
    expected_tables = {
        "users",
        "birth_profiles",
        "kundli_reports",
        "palmistry_reports",
        "numerology_reports",
        "chat_sessions",
        "chat_messages",
        "transactions",
        "bphs_chapters",
        "bphs_rules",
        "bphs_passages",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


def test_astro_engine_lahiri_kundli_deterministic() -> None:
    engine = AstroEngine()
    result = engine.calculate_kundli(
        dob=date(1995, 8, 15),
        tob=time(9, 30, 0),
        latitude=28.6139,
        longitude=77.2090,
        timezone_offset=5.5,
        reference_date=date(2026, 12, 16),
    )

    assert result.ayanamsa_type == "LAHIRI"
    assert 23.0 < result.ayanamsa_value < 25.0
    assert set(result.planets.keys()) == {
        "Sun",
        "Moon",
        "Mars",
        "Mercury",
        "Jupiter",
        "Venus",
        "Saturn",
        "Rahu",
        "Ketu",
    }
    assert len(result.d1_chart.houses) == 12
    assert len(result.d9_chart.houses) == 12
    assert len(result.bhava_chalit_chart.houses) == 12

    # Rahu and Ketu must be exactly 180 degrees apart
    rahu_lon = result.planets["Rahu"].longitude
    ketu_lon = result.planets["Ketu"].longitude
    diff = abs((ketu_lon - rahu_lon) % 360.0 - 180.0)
    assert diff < 1e-4

    # Vimshottari Dasha timeline must cover ~120 years continuously
    dashas = result.vimshottari_dasha.mahadashas
    assert len(dashas) >= 9
    assert dashas[0].start_date == date(1995, 8, 15)
    assert result.vimshottari_dasha.current_active.mahadasha in result.planets
    assert len(result.yogas) >= 9

    # Stage 2 BPHS extended checks
    ext = result.bphs_extended
    assert ext is not None
    assert len(ext.shodashvarga) == 10  # Ascendant + 9 planets
    assert len(ext.vimsopaka_bala) == 9
    assert len(ext.shadbala) == 7
    assert set(ext.upagrahas.keys()) == {
        "Dhuma", "Vyatipata", "Parivesha", "Indrachapa", "Upaketu", "Gulika", "Pranapada"
    }
    assert len(ext.bhava_padas) == 12
    assert len(ext.chara_karakas) == 7
    assert len(ext.avasthas) == 9
    assert len(ext.bhava_lord_placements) == 12


@pytest.mark.asyncio
async def test_bphs_matcher_queries_postgres_with_zero_ai() -> None:
    raw = AstroEngine().calculate_kundli(
        dob=date(1995, 8, 15),
        tob=time(9, 30, 0),
        latitude=28.6139,
        longitude=77.2090,
        timezone_offset=5.5,
        reference_date=date(2026, 12, 16),
    )
    try:
        async with AsyncSessionLocal() as db:
            dossier = await BPHSMatcherService().match_chart(db=db, raw_kundli=raw)
    finally:
        await engine.dispose()

    assert dossier.total_rules_matched >= 20
    assert len(dossier.bhava_lord_effects) >= 8
    assert len(dossier.planetary_avasthas) >= 5
    assert len(dossier.house_by_house_effects) >= 5


@pytest.mark.asyncio
async def test_bphs_kundli_pdf_generation_north_and_south() -> None:
    raw = AstroEngine().calculate_kundli(
        dob=date(1995, 8, 15),
        tob=time(9, 30, 0),
        latitude=28.6139,
        longitude=77.2090,
        timezone_offset=5.5,
        reference_date=date(2026, 12, 16),
    )
    try:
        async with AsyncSessionLocal() as db:
            dossier = await BPHSMatcherService().match_chart(db=db, raw_kundli=raw)
    finally:
        await engine.dispose()

    pdf_svc = KundliPdfService()
    north_bytes = pdf_svc.generate_pdf(
        profile_name="Aarav Sharma",
        birth_profile=None,
        raw_kundli=raw,
        dossier=dossier,
        chart_style="north",
    )
    south_bytes = pdf_svc.generate_pdf(
        profile_name="Aarav Sharma",
        birth_profile=None,
        raw_kundli=raw,
        dossier=dossier,
        chart_style="south",
    )
    assert north_bytes.startswith(b"%PDF-")
    assert south_bytes.startswith(b"%PDF-")
    assert len(north_bytes) > 20_000
    assert len(south_bytes) > 20_000


def test_numerology_engine_loshu_and_planes() -> None:
    engine = NumerologyEngine()
    raw = engine.calculate(
        full_name="Aarav Sharma",
        dob=date(1995, 8, 15),
        gender=GenderType.MALE,
        reference_year=2026,
    )

    # Day 15 -> Mulank 6; 1+5+0+8+1+9+9+5 = 38 -> 11 -> 2 -> Bhagyank 2
    assert raw.mulank == 6
    assert raw.bhagyank == 2
    assert raw.loshu_matrix == [[4, 9, 2], [3, 5, 7], [8, 1, 6]]
    assert len(raw.planes) == 8
    assert raw.chaldean_compound_number > 0
    assert 1 <= raw.personal_year <= 9


@pytest.mark.asyncio
async def test_fastapi_public_endpoints_and_health() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        kundli_resp = await client.post(
            "/api/v1/kundli/public-free",
            json={
                "dob": "1995-08-15",
                "tob": "09:30:00",
                "latitude": 28.6139,
                "longitude": 77.2090,
                "timezone_offset": 5.5,
            },
        )
        assert kundli_resp.status_code == 200
        k_data = kundli_resp.json()
        assert k_data["ayanamsa_type"] == "LAHIRI"
        assert len(k_data["d1_chart"]["houses"]) == 12

        num_resp = await client.post(
            "/api/v1/numerology/public-calculator",
            json={
                "full_name": "Aarav Sharma",
                "dob": "1995-08-15",
                "gender": "male",
            },
        )
        assert num_resp.status_code == 200
        n_data = num_resp.json()
        assert n_data["mulank"] == 6
        assert n_data["bhagyank"] == 2

        packs_resp = await client.get("/api/v1/payments/packs")
        assert packs_resp.status_code == 200
        assert len(packs_resp.json()) == 3


def test_gemini_client_initializes_from_service_account_json(tmp_path: Path) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem_key = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")

    sa_file = tmp_path / "sa.json"
    sa_file.write_text(
        json.dumps(
            {
                "type": "service_account",
                "project_id": "kaggle-submission2-509111",
                "private_key_id": "test-key-id",
                "private_key": pem_key,
                "client_email": "astroai@kaggle-submission2-509111.iam.gserviceaccount.com",
                "client_id": "1234567890",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        ),
        encoding="utf-8",
    )

    cfg = Settings(
        GEMINI_SERVICE_ACCOUNT_JSON_PATH=str(sa_file),
        GEMINI_VERTEX_LOCATION="us-central1",
        GEMINI_API_KEY="",
        OPENAI_API_KEY="",
    )
    client = build_gemini_client(cfg)
    assert client is not None
    assert client.vertexai is True
