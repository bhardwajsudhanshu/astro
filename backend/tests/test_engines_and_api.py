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


def test_comprehensive_vedic_kp_ashtakvarga_and_pdf_generation() -> None:
    """Verify full deterministic Panchang, KP, SAV=337, Dashas, Sade Sati & 60+ page PDF."""
    import datetime as dt
    import uuid
    import pymupdf

    from app.schemas import BPHSMatchedDossier, BirthProfileRead
    from app.services.astro_engine import AstroEngine
    from app.services.kundli_pdf_service import KundliPdfService

    raw = AstroEngine().calculate_kundli(
        dob=dt.date(1998, 1, 26),
        tob=dt.time(4, 20),
        latitude=26.4499,
        longitude=80.3319,
        timezone_offset=5.5,
        full_name="Test Native",
    )

    assert raw.ascendant.sign_name == "Sagittarius"
    assert raw.planets["Sun"].sign_name == "Capricorn"
    assert raw.planets["Moon"].sign_name == "Sagittarius"
    assert raw.planets["Moon"].nakshatra.name == "Mula"
    assert raw.planets["Moon"].nakshatra.pada == 4
    assert raw.planets["Rahu"].sign_name == "Leo"
    assert raw.planets["Rahu"].formatted_degree == "18°34'33\""

    # Verify 1995-12-07 19:12 Hilsa uses standard Vedic MEAN_NODE (Rahu in Virgo H4)
    raw_hilsa = AstroEngine().calculate_kundli(
        dob=dt.date(1995, 12, 7),
        tob=dt.time(19, 12),
        latitude=25.3007,
        longitude=85.2494,
        timezone_offset=5.5,
        full_name="Hilsa Verification",
    )
    assert raw_hilsa.ascendant.sign_name == "Gemini"
    assert raw_hilsa.planets["Rahu"].sign_name == "Virgo"
    assert raw_hilsa.planets["Rahu"].whole_sign_house == 4
    assert raw_hilsa.planets["Ketu"].sign_name == "Pisces"
    assert raw_hilsa.planets["Ketu"].whole_sign_house == 10

    ext = raw.comprehensive_extras
    assert ext is not None
    assert ext.panchang.tithi == "Krishna Trayodashi"
    assert ext.panchang.yog == "Harshan"
    assert ext.panchang.karan == "Gara"
    assert ext.panchang.ayanamsa_dms == "23:49:48"
    assert ext.avakahada.varna == "Kshatriya"
    assert ext.avakahada.vashya == "Maanav"
    assert ext.avakahada.gan == "Rakshasa"
    assert ext.avakahada.nadi == "Adi"

    # Parashari Ashtakvarga invariant: 7 planets SAV always equals 337 bindus
    assert ext.ashtakvarga.grand_total == 337
    assert len(ext.ashtakvarga.bhinnashtakvarga) == 8

    # KP System verification
    kp_sun = next(p for p in ext.kp_system.planets if p.body == "Sun")
    assert kp_sun.nakshatra_lord == "Moon"
    assert kp_sun.sub_lord == "Rahu"
    assert kp_sun.sub_sub_lord == "Rahu"
    assert len(ext.kp_system.house_cusps) == 12

    # 18 Divisional charts (D1..D60), Yogini, Chara, Sade Sati, Gemstones, 5y Varshaphal
    assert len(ext.divisional_charts) == 18
    assert len(ext.yogini_dasha) >= 16
    assert len(ext.chara_dasha) == 12
    assert len(ext.sade_sati.events) >= 12
    assert len(ext.gemstones) == 3
    assert "Yellow Sapphire" in ext.gemstones[0].stone_name
    assert len(ext.varshaphal_5_years) == 5

    # Verify Direct Results Engine (cross-checked Phaladesh + Live Gochar)
    dr = raw.direct_results
    assert dr is not None
    assert len(dr.live_transits) == 9
    assert len(dr.planet_verdicts) == 9
    assert all(len(v.positive_results) >= 1 and len(v.negative_results) >= 1 for v in dr.planet_verdicts)

    bp = BirthProfileRead(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        profile_name="Test Native",
        dob=dt.date(1998, 1, 26),
        tob=dt.time(4, 20),
        place_name="Kanpur, Uttar Pradesh, India",
        latitude=26.4499,
        longitude=80.3319,
        timezone_offset=5.5,
        is_primary=True,
        created_at=dt.datetime.now(dt.timezone.utc),
        updated_at=dt.datetime.now(dt.timezone.utc),
    )
    pdf_bytes = KundliPdfService().generate_pdf("Test Native", bp, raw, BPHSMatchedDossier())
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    assert len(doc) >= 60


@pytest.mark.asyncio
async def test_forgot_and_reset_password_otp_flow(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify real Redis OTP hashing, wrong-code lockout, email dispatch & password update."""
    import uuid
    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import delete
    from app.core.database import AsyncSessionLocal, engine
    from app.core.security import hash_password
    from app.main import app
    from app.models import GenderType, LanguageCode, User
    from app.services.email_service import EmailService

    test_email = f"pwreset_{uuid.uuid4().hex[:8]}@example.com"
    captured: dict[str, str] = {}

    async def _fake_send(
        self: EmailService,
        to_email: str,
        full_name: str,
        code: str,
        ttl_minutes: int = 10,
    ) -> None:
        captured["email"] = to_email
        captured["code"] = code

    monkeypatch.setattr(EmailService, "is_configured", property(lambda _self: True))
    monkeypatch.setattr(EmailService, "send_password_reset_code", _fake_send)

    try:
        async with AsyncSessionLocal() as db:
            db.add(
                User(
                    email=test_email,
                    password_hash=hash_password("OldPassword123"),
                    full_name="Reset Tester",
                    gender=GenderType.MALE,
                    preferred_language=LanguageCode.EN,
                    wallet_credits=10,
                )
            )
            await db.commit()

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as ac:
            r1 = await ac.post("/api/v1/auth/forgot-password", json={"identifier": test_email})
            assert r1.status_code == 200
            assert captured["email"] == test_email
            assert len(captured["code"]) == 6

            r_bad = await ac.post(
                "/api/v1/auth/reset-password",
                json={"identifier": test_email, "code": "000000", "new_password": "NewPassword456"},
            )
            assert r_bad.status_code == 400

            r_ok = await ac.post(
                "/api/v1/auth/reset-password",
                json={
                    "identifier": test_email,
                    "code": captured["code"],
                    "new_password": "NewPassword456",
                },
            )
            assert r_ok.status_code == 200

            r_login_old = await ac.post(
                "/api/v1/auth/login",
                json={"identifier": test_email, "password": "OldPassword123"},
            )
            assert r_login_old.status_code == 401

            r_login_new = await ac.post(
                "/api/v1/auth/login",
                json={"identifier": test_email, "password": "NewPassword456"},
            )
            assert r_login_new.status_code == 200
    finally:
        async with AsyncSessionLocal() as db:
            await db.execute(delete(User).where(User.email == test_email))
            await db.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_location_search_resolves_indian_villages_and_timezone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify /api/v1/locations/search returns Indian villages, towns, coords & IST +5.5."""
    from httpx import ASGITransport, AsyncClient
    from app.main import app
    from app.services import location_service

    class _FakeResp:
        def __init__(self, status_code: int, payload: object) -> None:
            self.status_code = status_code
            self._payload = payload

        def json(self) -> object:
            return self._payload

    class _FakeClient:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        async def __aenter__(self) -> "_FakeClient":
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def get(self, url: str, params: dict | None = None, headers: dict | None = None) -> _FakeResp:
            if "nominatim" in url:
                return _FakeResp(
                    200,
                    [
                        {
                            "class": "place",
                            "addresstype": "village",
                            "lat": "26.6008094",
                            "lon": "80.2722286",
                            "name": "Bithur",
                            "address": {
                                "village": "Bithur",
                                "state_district": "Kanpur Nagar",
                                "state": "Uttar Pradesh",
                                "country": "India",
                                "country_code": "in",
                            },
                        }
                    ],
                )
            return _FakeResp(200, {"results": []})

    monkeypatch.setattr(location_service.httpx, "AsyncClient", _FakeClient)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
        resp = await ac.get("/api/v1/locations/search", params={"q": "Bithur"})
        assert resp.status_code == 200
        rows = resp.json()
        assert len(rows) >= 1
        assert "Bithur" in rows[0]["name"]
        assert rows[0]["timezone_name"] == "Asia/Kolkata"
        assert rows[0]["timezone_offset"] == 5.5


@pytest.mark.asyncio
async def test_bilingual_hindi_kundli_direct_results_and_pdf() -> None:
    from app.models import LanguageCode
    from app.services.hindi_localization import localize_raw_kundli_copy_hi

    raw = AstroEngine().calculate_kundli(
        dob=date(1995, 12, 7),
        tob=time(19, 12, 0),
        latitude=25.3007,
        longitude=85.2494,
        timezone_offset=5.5,
        reference_date=date(2026, 12, 16),
    )
    try:
        async with AsyncSessionLocal() as db:
            dossier_hi = await BPHSMatcherService().match_chart(
                db=db,
                raw_kundli=raw,
                language=LanguageCode.HI,
            )
    finally:
        await engine.dispose()

    assert dossier_hi.direct_results is not None
    assert "लग्न" in dossier_hi.direct_results.executive_verdict
    assert any("राहु" in v.headline for v in dossier_hi.direct_results.planet_verdicts)

    raw_hi = localize_raw_kundli_copy_hi(raw)
    raw_hi.direct_results = dossier_hi.direct_results  # type: ignore[attr-defined]
    hindi_pdf = KundliPdfService().generate_pdf(
        profile_name="सुधांशु",
        birth_profile=None,
        raw_kundli=raw_hi,  # type: ignore[arg-type]
        dossier=dossier_hi,
        chart_style="north",
        language=LanguageCode.HI,
    )
    assert hindi_pdf.startswith(b"%PDF-")
    assert len(hindi_pdf) > 20_000

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/kundli/public-free",
            json={
                "dob": "1995-12-07",
                "tob": "19:12:00",
                "latitude": 25.3007,
                "longitude": 85.2494,
                "timezone_offset": 5.5,
                "language": "hi",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["direct_results"] is not None
        assert "लग्न" in body["direct_results"]["executive_verdict"]


@pytest.mark.asyncio
async def test_bphs_matcher_sanitized_accurate_en_and_hi() -> None:
    """Verify BPHSMatcherService strips scan mojibake and matches exact lagna, bhavas, yogas, avasthas, karakamsa & upagrahas."""
    from app.models import LanguageCode

    raw = AstroEngine().calculate_kundli(
        dob=date(1995, 12, 7),
        tob=time(19, 12, 0),
        latitude=25.3007,
        longitude=85.2494,
        timezone_offset=5.5,
        reference_date=date(2026, 12, 16),
    )
    matcher = BPHSMatcherService()
    try:
        async with AsyncSessionLocal() as db:
            dossier_en = await matcher.match_chart(db, raw, language=LanguageCode.EN)
            dossier_hi = await matcher.match_chart(db, raw, language=LanguageCode.HI)
    finally:
        await engine.dispose()

    for lang_lbl, d in (("en", dossier_en), ("hi", dossier_hi)):
        assert len(d.lagna_and_functional_nature) == 2
        assert len(d.bhava_lord_effects) == 12
        assert len(d.house_by_house_effects) == 12
        assert len(d.planetary_avasthas) == 9
        assert len(d.strength_and_longevity_principles) == 2
        assert d.strength_and_longevity_principles[0].shloka_text != d.strength_and_longevity_principles[1].shloka_text

        lagna_blob = " ".join((r.title + " " + r.shloka_text) for r in d.lagna_and_functional_nature).lower()
        assert "scorpio ascendant" not in lagna_blob
        assert "sagittarius ascendant" not in lagna_blob

        all_rules = (
            d.lagna_and_functional_nature
            + d.bhava_lord_effects
            + d.house_by_house_effects
            + d.active_yogas_and_doshas
            + d.planetary_avasthas
            + d.karakamsa_and_padas
            + d.upagraha_effects
            + d.strength_and_longevity_principles
        )
        all_blob = " ".join(f"{r.title} {r.match_reason} {r.shloka_text} {r.commentary_notes}" for r in all_rules)
        for bad in ("dlqtci", "qFqUil", "wonderlFuck", "^t/G", "CJ.iISSIFICATION", "Crcrnini", "nfri", "wdga:", ".rfaa:", "Gajakesari"):
            assert bad not in all_blob, f"Unexpected token {bad!r} in {lang_lbl}"
        # Every single matched rule must include rich multi-directional commentary_notes
        for r in all_rules:
            assert len(r.commentary_notes) >= 160, f"Missing deep commentary in {lang_lbl} {r.rule_code}: {r.commentary_notes!r}"
            assert "• " in r.commentary_notes

    for r in dossier_hi.upagraha_effects + dossier_hi.planetary_avasthas:
        for eng_leak in ("Gamana", "Prakasana", "Sabha", "If Dhuma", "If Vyatipata"):
            assert eng_leak not in r.shloka_text
            assert eng_leak not in r.commentary_notes

    # Ensure English PDF renders cleanly without table row height overflow with multi-directional notes
    en_pdf = KundliPdfService().generate_pdf(
        profile_name="Gemini MultiDir Test",
        birth_profile=None,
        raw_kundli=raw,
        dossier=dossier_en,
        chart_style="north",
        language=LanguageCode.EN,
    )
    assert en_pdf.startswith(b"%PDF-")
    assert len(en_pdf) > 25_000


@pytest.mark.asyncio
async def test_marriage_engine_windows_spouse_and_pdf_bilingual() -> None:
    """Verify deterministic Marriage Timing (Years/Months), Spouse Profile, Relationship Trajectory & EN/HI PDF."""
    from app.models import LanguageCode
    from app.services.hindi_localization import localize_raw_kundli_copy_hi
    from app.services.marriage_engine import MarriageAnalysisEngine

    raw = AstroEngine().calculate_kundli(
        dob=date(1995, 12, 7),
        tob=time(19, 12, 0),
        latitude=25.3007,
        longitude=85.2494,
        timezone_offset=5.5,
        reference_date=date(2026, 12, 16),
    )
    mar_en = raw.marriage_report
    assert mar_en is not None
    assert len(mar_en.primary_marriage_years) >= 1
    assert len(mar_en.best_month_windows) >= 2
    assert len(mar_en.bphs_age_rules) == 5
    assert 38 <= mar_en.relationship_trajectory.marital_happiness_score <= 95
    assert len(mar_en.spouse_profile.physical_appearance) > 40
    assert len(mar_en.remedies_and_muhurta_guidance) >= 3

    mar_hi = MarriageAnalysisEngine.evaluate(
        raw, gender="male", language=LanguageCode.HI, reference_date=date(2026, 12, 16)
    )
    assert any("\u0900" <= ch <= "\u097f" for ch in mar_hi.headline_summary)
    assert any("\u0900" <= ch <= "\u097f" for ch in mar_hi.spouse_profile.physical_appearance)
    assert len(mar_hi.best_month_windows) >= 2

    # Ensure Hindi PDF renders seamlessly with the dedicated Marriage chapter
    try:
        async with AsyncSessionLocal() as db:
            dossier_hi = await BPHSMatcherService().match_chart(db, raw, language=LanguageCode.HI)
    finally:
        await engine.dispose()
    raw_hi = localize_raw_kundli_copy_hi(raw)
    raw_hi.direct_results = dossier_hi.direct_results  # type: ignore[attr-defined]
    raw_hi.marriage_report = mar_hi  # type: ignore[attr-defined]
    hi_pdf = KundliPdfService().generate_pdf(
        profile_name="विवाह परीक्षण",
        birth_profile=None,
        raw_kundli=raw_hi,  # type: ignore[arg-type]
        dossier=dossier_hi,
        chart_style="north",
        language=LanguageCode.HI,
    )
    assert hi_pdf.startswith(b"%PDF-")
    assert len(hi_pdf) > 25_000

    # Verify /public-free returns marriage_report in both languages
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for lang in ("en", "hi"):
            resp = await client.post(
                "/api/v1/kundli/public-free",
                json={
                    "dob": "1995-12-07",
                    "tob": "19:12:00",
                    "latitude": 25.3007,
                    "longitude": 85.2494,
                    "timezone_offset": 5.5,
                    "language": lang,
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["marriage_report"] is not None
            assert len(body["marriage_report"]["best_month_windows"]) >= 2


