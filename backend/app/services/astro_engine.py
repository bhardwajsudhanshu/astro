"""Deterministic Vedic Jyotish Calculation Engine powered by Swiss Ephemeris (Lahiri Ayanamsa)."""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Final

import swisseph as swe

from app.models import GenderType, LanguageCode
from app.schemas import (
    ActiveDashaSnapshot,
    AntardashaPeriod,
    ChartData,
    DashaTimeline,
    HousePlacement,
    MahadashaPeriod,
    NakshatraInfo,
    PlanetPosition,
    PratyantardashaPeriod,
    RawKundliData,
    YogaDetectionResult,
)
from app.services.bphs_calculations import (
    compute_bphs_extended,
    detect_extended_bphs_yogas,
)
from app.services.direct_results_engine import DirectResultsEngine
from app.services.marriage_engine import MarriageAnalysisEngine
from app.services.vedic_advanced_engine import VedicAdvancedEngine

# Module-level lock because pyswisseph maintains global C state for sidereal mode / ephe path.
_SWE_LOCK = threading.Lock()

DAYS_PER_SOLAR_YEAR: Final[float] = 365.2425
NAKSHATRA_SPAN_DEG: Final[float] = 360.0 / 27.0
PADA_SPAN_DEG: Final[float] = 360.0 / 108.0
NAVAMSA_SPAN_DEG: Final[float] = 30.0 / 9.0

RASHI_NAMES: Final[tuple[str, ...]] = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)

RASHI_LORDS: Final[dict[int, str]] = {
    1: "Mars",
    2: "Venus",
    3: "Mercury",
    4: "Moon",
    5: "Sun",
    6: "Mercury",
    7: "Venus",
    8: "Mars",
    9: "Jupiter",
    10: "Saturn",
    11: "Saturn",
    12: "Jupiter",
}

NAKSHATRAS: Final[tuple[tuple[str, str], ...]] = (
    ("Ashwini", "Ketu"),
    ("Bharani", "Venus"),
    ("Krittika", "Sun"),
    ("Rohini", "Moon"),
    ("Mrigashira", "Mars"),
    ("Ardra", "Rahu"),
    ("Punarvasu", "Jupiter"),
    ("Pushya", "Saturn"),
    ("Ashlesha", "Mercury"),
    ("Magha", "Ketu"),
    ("Purva Phalguni", "Venus"),
    ("Uttara Phalguni", "Sun"),
    ("Hasta", "Moon"),
    ("Chitra", "Mars"),
    ("Swati", "Rahu"),
    ("Vishakha", "Jupiter"),
    ("Anuradha", "Saturn"),
    ("Jyeshtha", "Mercury"),
    ("Mula", "Ketu"),
    ("Purva Ashadha", "Venus"),
    ("Uttara Ashadha", "Sun"),
    ("Shravana", "Moon"),
    ("Dhanishta", "Mars"),
    ("Shatabhisha", "Rahu"),
    ("Purva Bhadrapada", "Jupiter"),
    ("Uttara Bhadrapada", "Saturn"),
    ("Revati", "Mercury"),
)

VIMSHOTTARI_ORDER: Final[tuple[tuple[str, float], ...]] = (
    ("Ketu", 7.0),
    ("Venus", 20.0),
    ("Sun", 6.0),
    ("Moon", 10.0),
    ("Mars", 7.0),
    ("Rahu", 18.0),
    ("Jupiter", 16.0),
    ("Saturn", 19.0),
    ("Mercury", 17.0),
)

VIMSHOTTARI_YEARS: Final[dict[str, float]] = dict(VIMSHOTTARI_ORDER)

PLANET_SANSKRIT: Final[dict[str, str]] = {
    "Ascendant": "Lagna",
    "Sun": "Surya",
    "Moon": "Chandra",
    "Mars": "Mangala",
    "Mercury": "Budha",
    "Jupiter": "Guru",
    "Venus": "Shukra",
    "Saturn": "Shani",
    "Rahu": "Rahu",
    "Ketu": "Ketu",
}

# Classical Parashari dignity definitions (sign indices 1..12)
EXALTATION_SIGN: Final[dict[str, int]] = {
    "Sun": 1,
    "Moon": 2,
    "Mars": 10,
    "Mercury": 6,
    "Jupiter": 4,
    "Venus": 12,
    "Saturn": 7,
    "Rahu": 2,
    "Ketu": 8,
}

DEBILITATION_SIGN: Final[dict[str, int]] = {
    "Sun": 7,
    "Moon": 8,
    "Mars": 4,
    "Mercury": 12,
    "Jupiter": 10,
    "Venus": 6,
    "Saturn": 1,
    "Rahu": 8,
    "Ketu": 2,
}

OWN_SIGNS: Final[dict[str, tuple[int, ...]]] = {
    "Sun": (5,),
    "Moon": (4,),
    "Mars": (1, 8),
    "Mercury": (3, 6),
    "Jupiter": (9, 12),
    "Venus": (2, 7),
    "Saturn": (10, 11),
    "Rahu": (11,),
    "Ketu": (8,),
}

# Moolatrikona: (sign_index, min_degree, max_degree)
MOOLATRIKONA_RANGES: Final[dict[str, tuple[int, float, float]]] = {
    "Sun": (5, 0.0, 20.0),
    "Moon": (2, 3.0, 30.0),
    "Mars": (1, 0.0, 12.0),
    "Mercury": (6, 15.0, 20.0),
    "Jupiter": (9, 0.0, 10.0),
    "Venus": (7, 0.0, 15.0),
    "Saturn": (11, 0.0, 20.0),
}

# Natural Planetary Friendships (Naisargika Maitri)
NATURAL_FRIENDS: Final[dict[str, set[str]]] = {
    "Sun": {"Moon", "Mars", "Jupiter"},
    "Moon": {"Sun", "Mercury"},
    "Mars": {"Sun", "Moon", "Jupiter"},
    "Mercury": {"Sun", "Venus"},
    "Jupiter": {"Sun", "Moon", "Mars"},
    "Venus": {"Mercury", "Saturn"},
    "Saturn": {"Mercury", "Venus"},
    "Rahu": {"Venus", "Saturn", "Mercury"},
    "Ketu": {"Mars", "Venus", "Saturn"},
}

NATURAL_ENEMIES: Final[dict[str, set[str]]] = {
    "Sun": {"Venus", "Saturn"},
    "Moon": set(),
    "Mars": {"Mercury"},
    "Mercury": {"Moon"},
    "Jupiter": {"Mercury", "Venus"},
    "Venus": {"Sun", "Moon"},
    "Saturn": {"Sun", "Moon", "Mars"},
    "Rahu": {"Sun", "Moon", "Mars"},
    "Ketu": {"Sun", "Moon"},
}

KAAL_SARP_NAMES: Final[dict[int, str]] = {
    1: "Anant Kaal Sarp",
    2: "Kulik Kaal Sarp",
    3: "Vasuki Kaal Sarp",
    4: "Shankhpal Kaal Sarp",
    5: "Padma Kaal Sarp",
    6: "Mahapadma Kaal Sarp",
    7: "Takshak Kaal Sarp",
    8: "Karkotak Kaal Sarp",
    9: "Shankhchud Kaal Sarp",
    10: "Ghatak Kaal Sarp",
    11: "Vishdhar Kaal Sarp",
    12: "Sheshnag Kaal Sarp",
}


@dataclass(frozen=True)
class _RawBody:
    name: str
    longitude: float
    speed_lon: float
    is_retrograde: bool


def _normalize_deg(deg: float) -> float:
    return deg % 360.0


def _angular_distance(a: float, b: float) -> float:
    diff = abs(_normalize_deg(a) - _normalize_deg(b))
    return min(diff, 360.0 - diff)


def _circular_midpoint(start_deg: float, end_deg: float) -> float:
    span = (end_deg - start_deg) % 360.0
    return _normalize_deg(start_deg + (span / 2.0))


def _format_deg_in_sign(deg_in_sign: float) -> str:
    d = int(deg_in_sign)
    rem_min = (deg_in_sign - d) * 60.0
    m = int(rem_min)
    s = int(round((rem_min - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""


def _compute_nakshatra(longitude: float) -> NakshatraInfo:
    lon = _normalize_deg(longitude)
    idx = min(int(lon // NAKSHATRA_SPAN_DEG), 26)
    deg_in_nak = lon - (idx * NAKSHATRA_SPAN_DEG)
    pada = min(max(int(deg_in_nak // PADA_SPAN_DEG) + 1, 1), 4)
    name, lord = NAKSHATRAS[idx]
    return NakshatraInfo(
        index=idx + 1,
        name=name,
        lord=lord,
        pada=pada,
        degree_in_nakshatra=round(deg_in_nak, 6),
    )


def _compute_navamsa_sign_index(longitude: float) -> int:
    lon = _normalize_deg(longitude)
    total_navamsas = int(lon // NAVAMSA_SPAN_DEG)
    return (total_navamsas % 12) + 1


def _compute_dignity(planet_name: str, sign_idx: int, deg_in_sign: float) -> str:
    if planet_name == "Ascendant":
        return "neutral"
    if EXALTATION_SIGN.get(planet_name) == sign_idx:
        # Mercury is exalted in Virgo 0-15, Moolatrikona 15-20, Own 20-30.
        if planet_name == "Mercury" and deg_in_sign > 15.0:
            pass
        # Moon is exalted in Taurus 0-3, Moolatrikona 3-30.
        elif planet_name == "Moon" and deg_in_sign > 3.0:
            pass
        else:
            return "exalted"

    if DEBILITATION_SIGN.get(planet_name) == sign_idx:
        return "debilitated"

    moola = MOOLATRIKONA_RANGES.get(planet_name)
    if moola is not None:
        m_sign, m_start, m_end = moola
        if sign_idx == m_sign and m_start <= deg_in_sign <= m_end:
            return "moolatrikona"

    if sign_idx in OWN_SIGNS.get(planet_name, ()):
        return "own_sign"

    sign_lord = RASHI_LORDS[sign_idx]
    if sign_lord in NATURAL_FRIENDS.get(planet_name, set()):
        return "friend"
    if sign_lord in NATURAL_ENEMIES.get(planet_name, set()):
        return "enemy"
    return "neutral"


def _is_planet_combust(
    planet_name: str,
    planet_lon: float,
    sun_lon: float,
    is_retrograde: bool,
) -> bool:
    if planet_name in {"Ascendant", "Sun", "Rahu", "Ketu"}:
        return False

    orb_map: dict[str, float] = {
        "Moon": 12.0,
        "Mars": 17.0,
        "Mercury": 12.0 if is_retrograde else 14.0,
        "Jupiter": 11.0,
        "Venus": 8.0 if is_retrograde else 10.0,
        "Saturn": 15.0,
    }
    orb = orb_map.get(planet_name)
    if orb is None:
        return False
    return _angular_distance(planet_lon, sun_lon) <= orb


def _resolve_bhava_chalit_house(planet_lon: float, madhyas: list[float]) -> int:
    """Resolve Sripati Bhava Chalit house (1..12) from 12 Bhava Madhyas."""
    lon = _normalize_deg(planet_lon)
    for idx in range(12):
        prev_m = madhyas[(idx - 1) % 12]
        curr_m = madhyas[idx]
        next_m = madhyas[(idx + 1) % 12]
        start_sandhi = _circular_midpoint(prev_m, curr_m)
        end_sandhi = _circular_midpoint(curr_m, next_m)
        span = (end_sandhi - start_sandhi) % 360.0
        offset = (lon - start_sandhi) % 360.0
        if offset < span:
            return idx + 1

    # Fallback to nearest Bhava Madhya in rare floating-point boundary cases
    nearest_idx = min(range(12), key=lambda i: _angular_distance(lon, madhyas[i]))
    return nearest_idx + 1


class AstroEngine:
    """Deterministic Vedic Jyotish engine using Swiss Ephemeris with Lahiri Ayanamsa."""

    def __init__(
        self,
        ephe_path: str | None = None,
        use_true_node: bool = False,
    ) -> None:
        self._ephe_path = ephe_path or os.getenv("SWISSEPH_EPHE_PATH")
        self._use_true_node = use_true_node

    def calculate_kundli(
        self,
        dob: date,
        tob: time,
        latitude: float,
        longitude: float,
        timezone_offset: float,
        reference_date: date | None = None,
        full_name: str = "Seeker",
        gender: GenderType = GenderType.MALE,
    ) -> RawKundliData:
        """Compute complete sidereal Kundli, D1, D9, Bhava Chalit, Dashas, and Yogas."""
        local_dt = datetime.combine(dob, tob)
        utc_dt = local_dt - timedelta(hours=timezone_offset)
        utc_hour_decimal = (
            utc_dt.hour
            + (utc_dt.minute / 60.0)
            + (utc_dt.second / 3600.0)
            + (utc_dt.microsecond / 3_600_000_000.0)
        )

        with _SWE_LOCK:
            if self._ephe_path and os.path.isdir(self._ephe_path):
                swe.set_ephe_path(self._ephe_path)
            swe.set_sid_mode(swe.SIDM_LAHIRI)

            jd_ut = swe.julday(
                utc_dt.year,
                utc_dt.month,
                utc_dt.day,
                utc_hour_decimal,
                swe.GREG_CAL,
            )
            ayanamsa_val = float(swe.get_ayanamsa_ut(jd_ut))

            ephemeris_mode = "SWIEPH"
            base_flag = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
            try:
                swe.calc_ut(jd_ut, swe.SUN, base_flag)
            except swe.Error:
                ephemeris_mode = "MOSEPH"
                base_flag = swe.FLG_MOSEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

            planet_ids: dict[str, int] = {
                "Sun": swe.SUN,
                "Moon": swe.MOON,
                "Mars": swe.MARS,
                "Mercury": swe.MERCURY,
                "Jupiter": swe.JUPITER,
                "Venus": swe.VENUS,
                "Saturn": swe.SATURN,
                "Rahu": swe.TRUE_NODE if self._use_true_node else swe.MEAN_NODE,
            }

            raw_bodies: dict[str, _RawBody] = {}
            for name, pid in planet_ids.items():
                xx, _ret = swe.calc_ut(jd_ut, pid, base_flag)
                lon = _normalize_deg(float(xx[0]))
                speed_lon = float(xx[3])
                if name in {"Sun", "Moon"}:
                    is_retro = False
                elif name == "Rahu":
                    is_retro = True
                else:
                    is_retro = speed_lon < 0.0
                raw_bodies[name] = _RawBody(
                    name=name,
                    longitude=lon,
                    speed_lon=speed_lon,
                    is_retrograde=is_retro,
                )

            rahu = raw_bodies["Rahu"]
            raw_bodies["Ketu"] = _RawBody(
                name="Ketu",
                longitude=_normalize_deg(rahu.longitude + 180.0),
                speed_lon=rahu.speed_lon,
                is_retrograde=True,
            )

            # Sidereal Sripati (Porphyry) cusps & Ascendant (Lagna)
            cusps_raw, ascmc = swe.houses_ex(
                jd_ut,
                latitude,
                longitude,
                b"O",
                swe.FLG_SIDEREAL,
            )

            # Local sunrise & sunset for Gulika, Pranapada, and Kala Bala
            sunrise_jd: float | None = None
            sunset_jd: float | None = None
            try:
                local_midnight_jd = jd_ut - (
                    (local_dt.hour + local_dt.minute / 60.0 + local_dt.second / 3600.0)
                    / 24.0
                )
                sr_res = swe.rise_trans(
                    local_midnight_jd,
                    swe.SUN,
                    swe.CALC_RISE | swe.BIT_DISC_CENTER,
                    (longitude, latitude, 0.0),
                )
                if sr_res[0] == 0:
                    sunrise_jd = float(sr_res[1][0])
                    ss_res = swe.rise_trans(
                        sunrise_jd,
                        swe.SUN,
                        swe.CALC_SET | swe.BIT_DISC_CENTER,
                        (longitude, latitude, 0.0),
                    )
                    if ss_res[0] == 0:
                        sunset_jd = float(ss_res[1][0])
            except swe.Error:
                sunrise_jd = None
                sunset_jd = None

        cusp_list = list(cusps_raw)
        if len(cusp_list) == 13:
            bhava_madhyas = [_normalize_deg(float(c)) for c in cusp_list[1:13]]
        else:
            bhava_madhyas = [_normalize_deg(float(c)) for c in cusp_list[:12]]

        lagna_lon = _normalize_deg(float(ascmc[0]))
        lagna_sign_idx = int(lagna_lon // 30.0) + 1
        lagna_deg_in_sign = lagna_lon % 30.0
        lagna_d9_sign_idx = _compute_navamsa_sign_index(lagna_lon)

        ascendant = PlanetPosition(
            name="Ascendant",
            sanskrit_name=PLANET_SANSKRIT["Ascendant"],
            longitude=round(lagna_lon, 6),
            degree_in_sign=round(lagna_deg_in_sign, 6),
            formatted_degree=_format_deg_in_sign(lagna_deg_in_sign),
            speed_longitude=0.0,
            sign_index=lagna_sign_idx,
            sign_name=RASHI_NAMES[lagna_sign_idx - 1],
            sign_lord=RASHI_LORDS[lagna_sign_idx],
            is_retrograde=False,
            is_combust=False,
            dignity="neutral",
            whole_sign_house=1,
            bhava_chalit_house=1,
            navamsa_sign_index=lagna_d9_sign_idx,
            navamsa_sign_name=RASHI_NAMES[lagna_d9_sign_idx - 1],
            navamsa_house=1,
            nakshatra=_compute_nakshatra(lagna_lon),
        )

        sun_lon = raw_bodies["Sun"].longitude
        planets: dict[str, PlanetPosition] = {}

        for p_name in (
            "Sun",
            "Moon",
            "Mars",
            "Mercury",
            "Jupiter",
            "Venus",
            "Saturn",
            "Rahu",
            "Ketu",
        ):
            body = raw_bodies[p_name]
            sign_idx = int(body.longitude // 30.0) + 1
            deg_in_sign = body.longitude % 30.0
            whole_house = ((sign_idx - lagna_sign_idx) % 12) + 1
            bhava_house = _resolve_bhava_chalit_house(body.longitude, bhava_madhyas)
            d9_sign_idx = _compute_navamsa_sign_index(body.longitude)
            d9_house = ((d9_sign_idx - lagna_d9_sign_idx) % 12) + 1

            planets[p_name] = PlanetPosition(
                name=p_name,
                sanskrit_name=PLANET_SANSKRIT[p_name],
                longitude=round(body.longitude, 6),
                degree_in_sign=round(deg_in_sign, 6),
                formatted_degree=_format_deg_in_sign(deg_in_sign),
                speed_longitude=round(body.speed_lon, 6),
                sign_index=sign_idx,
                sign_name=RASHI_NAMES[sign_idx - 1],
                sign_lord=RASHI_LORDS[sign_idx],
                is_retrograde=body.is_retrograde,
                is_combust=_is_planet_combust(
                    p_name, body.longitude, sun_lon, body.is_retrograde
                ),
                dignity=_compute_dignity(p_name, sign_idx, deg_in_sign),
                whole_sign_house=whole_house,
                bhava_chalit_house=bhava_house,
                navamsa_sign_index=d9_sign_idx,
                navamsa_sign_name=RASHI_NAMES[d9_sign_idx - 1],
                navamsa_house=d9_house,
                nakshatra=_compute_nakshatra(body.longitude),
            )

        d1_chart = self._build_chart(
            chart_type="D1",
            anchor_sign_idx=lagna_sign_idx,
            planets=planets,
            cusps=[((lagna_sign_idx - 1 + h) % 12) * 30.0 for h in range(12)],
            house_attr="whole_sign_house",
        )
        d9_chart = self._build_chart(
            chart_type="D9",
            anchor_sign_idx=lagna_d9_sign_idx,
            planets=planets,
            cusps=[((lagna_d9_sign_idx - 1 + h) % 12) * 30.0 for h in range(12)],
            house_attr="navamsa_house",
        )
        bhava_chalit_chart = self._build_chart(
            chart_type="BHAVA_CHALIT",
            anchor_sign_idx=lagna_sign_idx,
            planets=planets,
            cusps=bhava_madhyas,
            house_attr="bhava_chalit_house",
        )

        ref_date = reference_date or datetime.now(timezone.utc).date()
        dasha_timeline = self._calculate_vimshottari_dasha(
            birth_dt=local_dt,
            moon_position=planets["Moon"],
            reference_date=ref_date,
        )

        yogas = self._detect_yogas(planets=planets, ascendant=ascendant)
        yogas.extend(detect_extended_bphs_yogas(planets=planets, ascendant=ascendant))

        with _SWE_LOCK:
            swe.set_sid_mode(swe.SIDM_LAHIRI)
            bphs_extended = compute_bphs_extended(
                planets=planets,
                ascendant=ascendant,
                jd_ut=jd_ut,
                latitude=latitude,
                longitude=longitude,
                local_dt=local_dt,
                sunrise_jd=sunrise_jd,
                sunset_jd=sunset_jd,
            )
            ephe_bit = swe.FLG_SWIEPH if ephemeris_mode == "SWIEPH" else swe.FLG_MOSEPH
            comprehensive_extras = VedicAdvancedEngine.compute_all(
                dob=dob,
                tob=tob,
                latitude=latitude,
                longitude=longitude,
                timezone_offset=timezone_offset,
                jd_ut=jd_ut,
                ayanamsa_val=ayanamsa_val,
                ephe_flag=ephe_bit,
                ascendant=ascendant,
                planets=planets,
                vimshottari=dasha_timeline,
                full_name=full_name,
                gender=gender,
            )

        raw_data = RawKundliData(
            ayanamsa_type="LAHIRI",
            ayanamsa_value=round(ayanamsa_val, 6),
            julian_day_ut=round(jd_ut, 6),
            birth_datetime_local=local_dt.isoformat(),
            birth_datetime_utc=utc_dt.isoformat() + "Z",
            latitude=latitude,
            longitude=longitude,
            timezone_offset=timezone_offset,
            ephemeris_mode=ephemeris_mode,  # type: ignore[arg-type]
            ascendant=ascendant,
            planets=planets,
            d1_chart=d1_chart,
            d9_chart=d9_chart,
            bhava_chalit_chart=bhava_chalit_chart,
            vimshottari_dasha=dasha_timeline,
            yogas=yogas,
            bphs_extended=bphs_extended,
            comprehensive_extras=comprehensive_extras,
        )
        raw_data.direct_results = DirectResultsEngine.evaluate(raw_data)
        gender_val = gender.value if hasattr(gender, "value") else (str(gender) if gender else "other")
        raw_data.marriage_report = MarriageAnalysisEngine.evaluate(
            raw_data,
            gender=gender_val,
            language=LanguageCode.EN,
            reference_date=ref_date,
        )
        return raw_data

    @staticmethod
    def _build_chart(
        chart_type: str,
        anchor_sign_idx: int,
        planets: dict[str, PlanetPosition],
        cusps: list[float],
        house_attr: str,
    ) -> ChartData:
        house_planets: dict[int, list[str]] = {h: [] for h in range(1, 13)}
        for p_name, p_pos in planets.items():
            h_num = int(getattr(p_pos, house_attr))
            house_planets[h_num].append(p_name)

        houses: list[HousePlacement] = []
        for h_num in range(1, 13):
            if chart_type == "BHAVA_CHALIT":
                sign_idx = int(cusps[h_num - 1] // 30.0) + 1
            else:
                sign_idx = ((anchor_sign_idx - 1 + (h_num - 1)) % 12) + 1
            houses.append(
                HousePlacement(
                    house_number=h_num,
                    sign_index=sign_idx,
                    sign_name=RASHI_NAMES[sign_idx - 1],
                    sign_lord=RASHI_LORDS[sign_idx],
                    cusp_longitude=round(cusps[h_num - 1], 6),
                    planets_in_house=house_planets[h_num],
                )
            )

        return ChartData(
            chart_type=chart_type,  # type: ignore[arg-type]
            ascendant_sign_index=anchor_sign_idx,
            ascendant_sign_name=RASHI_NAMES[anchor_sign_idx - 1],
            houses=houses,
        )

    def _calculate_vimshottari_dasha(
        self,
        birth_dt: datetime,
        moon_position: PlanetPosition,
        reference_date: date,
    ) -> DashaTimeline:
        """Compute full 120-year Vimshottari Mahadasha, Antardasha, and Pratyantardasha."""
        birth_date = birth_dt.date()
        nak = moon_position.nakshatra
        start_lord = nak.lord
        start_idx = next(
            i for i, (planet, _) in enumerate(VIMSHOTTARI_ORDER) if planet == start_lord
        )

        traversed_fraction = nak.degree_in_nakshatra / NAKSHATRA_SPAN_DEG
        remaining_fraction = max(0.0, 1.0 - traversed_fraction)
        first_maha_total_years = VIMSHOTTARI_YEARS[start_lord]
        balance_years = first_maha_total_years * remaining_fraction
        elapsed_days = first_maha_total_years * traversed_fraction * DAYS_PER_SOLAR_YEAR

        # Anchor theoretical start of birth Mahadasha before birth for exact sub-period alignment
        cursor_dt = birth_dt - timedelta(days=elapsed_days)
        target_end_dt = birth_dt + timedelta(days=120.0 * DAYS_PER_SOLAR_YEAR)

        mahadashas: list[MahadashaPeriod] = []
        seq_idx = start_idx

        while cursor_dt < target_end_dt - timedelta(days=1):
            maha_planet, maha_years = VIMSHOTTARI_ORDER[seq_idx % 9]
            maha_duration_days = maha_years * DAYS_PER_SOLAR_YEAR
            maha_start_dt = cursor_dt
            maha_end_dt = maha_start_dt + timedelta(days=maha_duration_days)
            if maha_end_dt > target_end_dt:
                maha_end_dt = target_end_dt

            # Antardasha always begins with the Mahadasha lord itself
            antar_start_idx = seq_idx % 9
            antar_cursor = maha_start_dt
            antardashas: list[AntardashaPeriod] = []

            for a_offset in range(9):
                antar_planet, antar_years = VIMSHOTTARI_ORDER[
                    (antar_start_idx + a_offset) % 9
                ]
                antar_duration_days = (
                    (maha_years * antar_years) / 120.0
                ) * DAYS_PER_SOLAR_YEAR
                antar_end_dt = antar_cursor + timedelta(days=antar_duration_days)

                # Pratyantardasha begins with the Antardasha lord itself
                prat_start_idx = (antar_start_idx + a_offset) % 9
                prat_cursor = antar_cursor
                pratyantardashas: list[PratyantardashaPeriod] = []

                for p_offset in range(9):
                    prat_planet, prat_years = VIMSHOTTARI_ORDER[
                        (prat_start_idx + p_offset) % 9
                    ]
                    prat_duration_days = (
                        (maha_years * antar_years * prat_years) / 14400.0
                    ) * DAYS_PER_SOLAR_YEAR
                    prat_end_dt = prat_cursor + timedelta(days=prat_duration_days)

                    # Clip to [birth_dt, target_end_dt]
                    if prat_end_dt > birth_dt and prat_cursor < target_end_dt:
                        clipped_start = max(prat_cursor, birth_dt).date()
                        clipped_end = min(prat_end_dt, target_end_dt).date()
                        if clipped_end >= clipped_start:
                            pratyantardashas.append(
                                PratyantardashaPeriod(
                                    planet=prat_planet,
                                    start_date=clipped_start,
                                    end_date=clipped_end,
                                    duration_days=(clipped_end - clipped_start).days,
                                )
                            )
                    prat_cursor = prat_end_dt

                if antar_end_dt > birth_dt and antar_cursor < target_end_dt:
                    clipped_a_start = max(antar_cursor, birth_dt).date()
                    clipped_a_end = min(antar_end_dt, target_end_dt).date()
                    if clipped_a_end >= clipped_a_start:
                        antardashas.append(
                            AntardashaPeriod(
                                planet=antar_planet,
                                start_date=clipped_a_start,
                                end_date=clipped_a_end,
                                duration_days=(clipped_a_end - clipped_a_start).days,
                                pratyantardashas=pratyantardashas,
                            )
                        )
                antar_cursor = antar_end_dt

            clipped_m_start = max(maha_start_dt, birth_dt).date()
            clipped_m_end = min(maha_end_dt, target_end_dt).date()
            is_birth_balance = len(mahadashas) == 0 and elapsed_days > 0.001
            effective_years = round(
                (clipped_m_end - clipped_m_start).days / DAYS_PER_SOLAR_YEAR, 4
            )
            if effective_years > 0:
                mahadashas.append(
                    MahadashaPeriod(
                        planet=maha_planet,
                        start_date=clipped_m_start,
                        end_date=clipped_m_end,
                        years=effective_years,
                        is_balance_at_birth=is_birth_balance,
                        antardashas=antardashas,
                    )
                )

            cursor_dt = maha_start_dt + timedelta(days=maha_duration_days)
            seq_idx += 1

        active = self._find_active_dasha(
            mahadashas=mahadashas,
            reference_date=max(reference_date, birth_date),
        )

        return DashaTimeline(
            system="Vimshottari",
            birth_nakshatra=nak.name,
            birth_nakshatra_lord=nak.lord,
            moon_longitude=moon_position.longitude,
            balance_years_at_birth=round(balance_years, 4),
            current_active=active,
            mahadashas=mahadashas,
        )

    @staticmethod
    def _find_active_dasha(
        mahadashas: list[MahadashaPeriod],
        reference_date: date,
    ) -> ActiveDashaSnapshot:
        selected_maha = mahadashas[-1]
        for maha in mahadashas:
            if maha.start_date <= reference_date <= maha.end_date:
                selected_maha = maha
                break

        selected_antar = selected_maha.antardashas[-1]
        for antar in selected_maha.antardashas:
            if antar.start_date <= reference_date <= antar.end_date:
                selected_antar = antar
                break

        selected_prat = selected_antar.pratyantardashas[-1]
        for prat in selected_antar.pratyantardashas:
            if prat.start_date <= reference_date <= prat.end_date:
                selected_prat = prat
                break

        return ActiveDashaSnapshot(
            reference_date=reference_date,
            mahadasha=selected_maha.planet,
            mahadasha_start=selected_maha.start_date,
            mahadasha_end=selected_maha.end_date,
            antardasha=selected_antar.planet,
            antardasha_start=selected_antar.start_date,
            antardasha_end=selected_antar.end_date,
            pratyantardasha=selected_prat.planet,
            pratyantardasha_start=selected_prat.start_date,
            pratyantardasha_end=selected_prat.end_date,
        )

    def _detect_yogas(
        self,
        planets: dict[str, PlanetPosition],
        ascendant: PlanetPosition,
    ) -> list[YogaDetectionResult]:
        """Deterministically evaluate major Vedic Yogas and Doshas."""
        yogas: list[YogaDetectionResult] = []
        moon = planets["Moon"]
        sun = planets["Sun"]
        mars = planets["Mars"]
        mercury = planets["Mercury"]
        jupiter = planets["Jupiter"]
        venus = planets["Venus"]
        saturn = planets["Saturn"]
        rahu = planets["Rahu"]
        ketu = planets["Ketu"]

        # 1. Gajakesari Yoga: Jupiter in a Kendra (1, 4, 7, 10) from Moon
        jup_from_moon = ((jupiter.sign_index - moon.sign_index) % 12) + 1
        gajakesari_present = jup_from_moon in {1, 4, 7, 10}
        if gajakesari_present:
            if jupiter.dignity in {"exalted", "own_sign", "moolatrikona"} and not jupiter.is_combust:
                gk_sev = "high"
            elif jupiter.dignity == "debilitated" or jupiter.is_combust:
                gk_sev = "mild"
            else:
                gk_sev = "moderate"
            gk_details = (
                f"Jupiter ({jupiter.sign_name}, H{jupiter.whole_sign_house}) is in "
                f"house {jup_from_moon} from Moon ({moon.sign_name}). "
                f"Jupiter dignity: {jupiter.dignity}, combust: {jupiter.is_combust}."
            )
        else:
            gk_sev = "none"
            gk_details = (
                f"Jupiter is in house {jup_from_moon} from Moon (requires 1, 4, 7, or 10)."
            )
        yogas.append(
            YogaDetectionResult(
                code="GAJAKESARI_YOGA",
                name="Gajakesari Yoga",
                sanskrit_name="गजकेसरी योग",
                category="auspicious",
                is_present=gajakesari_present,
                severity=gk_sev,  # type: ignore[arg-type]
                involved_planets=["Jupiter", "Moon"],
                houses_involved=[jupiter.whole_sign_house, moon.whole_sign_house],
                details=gk_details,
            )
        )

        # 2. Budhaditya Yoga: Sun and Mercury in the same sign
        budhaditya_present = sun.sign_index == mercury.sign_index
        if budhaditya_present:
            sep = _angular_distance(sun.longitude, mercury.longitude)
            b_sev = "mild" if sep < 5.0 else "high" if not mercury.is_combust else "moderate"
            b_details = (
                f"Sun and Mercury conjoin in {sun.sign_name} (House {sun.whole_sign_house}), "
                f"angular separation {sep:.2f}° (Mercury combust={mercury.is_combust})."
            )
        else:
            b_sev = "none"
            b_details = (
                f"Sun is in {sun.sign_name} and Mercury is in {mercury.sign_name}."
            )
        yogas.append(
            YogaDetectionResult(
                code="BUDHADITYA_YOGA",
                name="Budhaditya Yoga",
                sanskrit_name="बुधादित्य योग",
                category="auspicious",
                is_present=budhaditya_present,
                severity=b_sev,  # type: ignore[arg-type]
                involved_planets=["Sun", "Mercury"],
                houses_involved=[sun.whole_sign_house, mercury.whole_sign_house],
                details=b_details,
            )
        )

        # 3. Pancha Mahapurusha Yogas (Mars, Mercury, Jupiter, Venus, Saturn)
        mahapurusha_specs = (
            ("RUCHAKA_YOGA", "Ruchaka Yoga", "रुचक योग", mars),
            ("BHADRA_YOGA", "Bhadra Yoga", "भद्र योग", mercury),
            ("HAMSA_YOGA", "Hamsa Yoga", "हंस योग", jupiter),
            ("MALAVYA_YOGA", "Malavya Yoga", "मालव्य योग", venus),
            ("SASA_YOGA", "Sasa Yoga", "शश योग", saturn),
        )
        strong_dignities = {"exalted", "moolatrikona", "own_sign"}
        for code, y_name, s_name, p in mahapurusha_specs:
            in_kendra = p.whole_sign_house in {1, 4, 7, 10}
            strong_sign = p.dignity in strong_dignities
            is_present = in_kendra and strong_sign
            sev = (
                "moderate"
                if is_present and p.is_combust
                else "high"
                if is_present
                else "none"
            )
            details = (
                f"{p.name} is in House {p.whole_sign_house} ({p.sign_name}) with "
                f"dignity '{p.dignity}'."
            )
            yogas.append(
                YogaDetectionResult(
                    code=code,
                    name=y_name,
                    sanskrit_name=s_name,
                    category="auspicious",
                    is_present=is_present,
                    severity=sev,  # type: ignore[arg-type]
                    involved_planets=[p.name],
                    houses_involved=[p.whole_sign_house],
                    details=details,
                )
            )

        # 4. Mangal Dosha (Kuja Dosha)
        mangal_houses = {1, 2, 4, 7, 8, 12}
        mars_lagna_h = mars.whole_sign_house
        mars_moon_h = ((mars.sign_index - moon.sign_index) % 12) + 1
        mars_venus_h = ((mars.sign_index - venus.sign_index) % 12) + 1

        from_lagna = mars_lagna_h in mangal_houses
        from_moon = mars_moon_h in mangal_houses

        # Classical cancellation (Bhanga) checks
        cancellations: list[str] = []
        if mars.dignity in {"own_sign", "exalted", "moolatrikona"}:
            cancellations.append(f"Mars is strong ({mars.dignity} in {mars.sign_name})")
        if (mars_lagna_h == 2 and mars.sign_index in {3, 6}) or (
            mars_lagna_h == 12 and mars.sign_index in {2, 7}
        ) or (mars_lagna_h == 4 and mars.sign_index in {1, 8}) or (
            mars_lagna_h == 7 and mars.sign_index in {4, 10}
        ) or (mars_lagna_h == 8 and mars.sign_index in {9, 12}):
            cancellations.append(f"Mars placed in sign-based exception ({mars.sign_name} H{mars_lagna_h})")
        jup_mars_diff = ((mars.sign_index - jupiter.sign_index) % 12) + 1
        if jup_mars_diff in {1, 5, 7, 9}:
            cancellations.append("Benefic Jupiter aspects or conjoins Mars")

        mangal_present = from_lagna or from_moon
        if not mangal_present:
            m_sev = "none"
            m_details = (
                f"Mars in House {mars_lagna_h} from Lagna and House {mars_moon_h} from Moon "
                "(outside houses 1, 2, 4, 7, 8, 12)."
            )
        elif cancellations:
            m_sev = "cancelled"
            m_details = (
                f"Mars in House {mars_lagna_h} from Lagna, House {mars_moon_h} from Moon, "
                f"House {mars_venus_h} from Venus; cancelled/mitigated because: "
                + "; ".join(cancellations)
                + "."
            )
        elif from_lagna and from_moon:
            m_sev = "high"
            m_details = (
                f"Active from both Lagna (H{mars_lagna_h}) and Moon (H{mars_moon_h}) "
                f"in {mars.sign_name}."
            )
        else:
            m_sev = "moderate" if from_lagna else "mild"
            m_details = (
                f"Mars in H{mars_lagna_h} from Lagna and H{mars_moon_h} from Moon "
                f"({mars.sign_name})."
            )

        yogas.append(
            YogaDetectionResult(
                code="MANGAL_DOSHA",
                name="Mangal Dosha",
                sanskrit_name="मंगल दोष (कुज दोष)",
                category="dosha",
                is_present=mangal_present,
                severity=m_sev,  # type: ignore[arg-type]
                involved_planets=["Mars", "Moon", "Jupiter"],
                houses_involved=[mars_lagna_h],
                details=m_details,
            )
        )

        # 5. Kaal Sarp Dosha: All 7 classical planets hemmed strictly on one side of Rahu-Ketu
        rahu_lon = rahu.longitude
        ketu_lon = ketu.longitude
        arc_rahu_to_ketu = (ketu_lon - rahu_lon) % 360.0  # ~180 deg

        classical_planets = (sun, moon, mars, mercury, jupiter, venus, saturn)
        on_rahu_ketu_side = all(
            0.0 < ((p.longitude - rahu_lon) % 360.0) < arc_rahu_to_ketu
            for p in classical_planets
        )
        on_ketu_rahu_side = all(
            arc_rahu_to_ketu < ((p.longitude - rahu_lon) % 360.0) < 360.0
            for p in classical_planets
        )
        kaal_sarp_present = on_rahu_ketu_side or on_ketu_rahu_side
        ks_type = KAAL_SARP_NAMES[rahu.whole_sign_house]

        if kaal_sarp_present:
            hemisphere = (
                "Rahu-to-Ketu (ascending)" if on_rahu_ketu_side else "Ketu-to-Rahu (descending)"
            )
            ks_sev = "high" if ascendant.whole_sign_house else "moderate"
            ks_details = (
                f"{ks_type} detected: all 7 classical planets lie in the {hemisphere} "
                f"hemisphere between Rahu (H{rahu.whole_sign_house}) and Ketu (H{ketu.whole_sign_house})."
            )
        else:
            ks_sev = "none"
            ks_details = (
                "Classical planets are distributed on both sides of the Rahu-Ketu axis."
            )

        yogas.append(
            YogaDetectionResult(
                code="KAAL_SARP_DOSHA",
                name=ks_type if kaal_sarp_present else "Kaal Sarp Dosha",
                sanskrit_name="काल सर्प दोष",
                category="dosha",
                is_present=kaal_sarp_present,
                severity=ks_sev,  # type: ignore[arg-type]
                involved_planets=["Rahu", "Ketu"],
                houses_involved=[rahu.whole_sign_house, ketu.whole_sign_house],
                details=ks_details,
            )
        )

        return yogas
