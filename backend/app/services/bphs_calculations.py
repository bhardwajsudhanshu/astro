"""Deterministic BPHS Vol. 1 astronomical & classical rule-parameter calculations."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Final

import swisseph as swe

from app.schemas import (
    BPHSExtendedData,
    BhavaLordPlacement,
    BhavaPadaItem,
    CharaKarakaItem,
    LagnaFunctionalProfile,
    PlanetAvasthaState,
    PlanetPosition,
    ShadbalaResult,
    UpagrahaPosition,
    VargaPlanetPlacement,
    VimsopakaStrength,
    YogaDetectionResult,
)

RASHI_NAMES: Final[tuple[str, ...]] = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)

RASHI_LORDS: Final[dict[int, str]] = {
    1: "Mars", 2: "Venus", 3: "Mercury", 4: "Moon",
    5: "Sun", 6: "Mercury", 7: "Venus", 8: "Mars",
    9: "Jupiter", 10: "Saturn", 11: "Saturn", 12: "Jupiter",
}

OWN_SIGNS: Final[dict[str, set[int]]] = {
    "Sun": {5},
    "Moon": {4},
    "Mars": {1, 8},
    "Mercury": {3, 6},
    "Jupiter": {9, 12},
    "Venus": {2, 7},
    "Saturn": {10, 11},
    "Rahu": {11},
    "Ketu": {8},
}

EXALTATION_SIGN: Final[dict[str, int]] = {
    "Sun": 1, "Moon": 2, "Mars": 10, "Mercury": 6,
    "Jupiter": 4, "Venus": 12, "Saturn": 7, "Rahu": 2, "Ketu": 8,
}

DEEP_EXALTATION_DEG: Final[dict[str, float]] = {
    "Sun": 10.0,         # Aries 10
    "Moon": 33.0,        # Taurus 3
    "Mars": 298.0,       # Capricorn 28
    "Mercury": 165.0,    # Virgo 15
    "Jupiter": 95.0,     # Cancer 5
    "Venus": 357.0,      # Pisces 27
    "Saturn": 200.0,     # Libra 20
}

DEEP_DEBILITATION_DEG: Final[dict[str, float]] = {
    p: (deg + 180.0) % 360.0 for p, deg in DEEP_EXALTATION_DEG.items()
}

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

NAISARGIKA_BALA: Final[dict[str, float]] = {
    "Sun": 60.0,
    "Moon": 51.43,
    "Venus": 42.86,
    "Jupiter": 34.29,
    "Mercury": 25.71,
    "Mars": 17.14,
    "Saturn": 8.57,
}

REQUIRED_SHADBALA_RUPAS: Final[dict[str, float]] = {
    "Sun": 6.5,
    "Moon": 6.0,
    "Mars": 5.0,
    "Mercury": 7.0,
    "Jupiter": 6.5,
    "Venus": 5.5,
    "Saturn": 5.0,
}

CHARA_KARAKA_ORDER: Final[tuple[tuple[str, str], ...]] = (
    ("AK", "Atmakaraka"),
    ("AmK", "Amatyakaraka"),
    ("BK", "Bhratrukaraka"),
    ("MK", "Matrukaraka"),
    ("PK", "Putrakaraka"),
    ("GK", "Gnatikaraka"),
    ("DK", "Darakaraka"),
)

SAYANADI_NAMES: Final[tuple[str, ...]] = (
    "Sayana", "Upavesana", "Netrapani", "Prakasana",
    "Gamana", "Agamana", "Sabha", "Agama",
    "Bhojana", "Nrityalipsa", "Kautuka", "Nidra",
)

PLANET_SAYANA_INDEX: Final[dict[str, int]] = {
    "Sun": 1, "Moon": 2, "Mars": 3, "Mercury": 4,
    "Jupiter": 5, "Venus": 6, "Saturn": 7, "Rahu": 8, "Ketu": 9,
}

# BPHS Ch. 7 Vimsopaka weights
SHADVARGA_WEIGHTS: Final[dict[str, float]] = {
    "D1": 6.0, "D2": 2.0, "D3": 4.0, "D9": 5.0, "D12": 2.0, "D30": 1.0,
}
SAPTAVARGA_WEIGHTS: Final[dict[str, float]] = {
    "D1": 5.0, "D2": 2.0, "D3": 3.0, "D7": 2.5, "D9": 4.5, "D12": 2.0, "D30": 1.0,
}
DASAVARGA_WEIGHTS: Final[dict[str, float]] = {
    "D1": 3.0, "D2": 1.5, "D3": 1.5, "D7": 1.5, "D9": 1.5,
    "D10": 1.5, "D12": 1.5, "D16": 1.5, "D30": 1.5, "D60": 5.0,
}
SHODASHVARGA_WEIGHTS: Final[dict[str, float]] = {
    "D1": 3.5, "D2": 1.0, "D3": 1.0, "D4": 0.5, "D7": 0.5, "D9": 3.0,
    "D10": 0.5, "D12": 0.5, "D16": 2.0, "D20": 0.5, "D24": 0.5, "D27": 0.5,
    "D30": 1.0, "D40": 0.5, "D45": 0.5, "D60": 4.0,
}


def _norm(deg: float) -> float:
    return deg % 360.0


def _ang_dist(a: float, b: float) -> float:
    d = abs(_norm(a) - _norm(b))
    return min(d, 360.0 - d)


def _format_deg_in_sign(deg: float) -> str:
    d_in = _norm(deg) % 30.0
    d = int(d_in)
    rem = (d_in - d) * 60.0
    m = int(rem)
    s = int(round((rem - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d:02d}°{m:02d}'{s:02d}\""


def compute_shodashvarga_signs(longitude: float) -> VargaPlanetPlacement:
    """Compute all 16 Parashari divisional sign indices (1..12) from sidereal longitude."""
    lon = _norm(longitude)
    sign = int(lon // 30.0) + 1
    deg = lon % 30.0
    is_odd = (sign % 2) == 1
    modality = (sign - 1) % 3  # 0=Movable, 1=Fixed, 2=Dual
    element = (sign - 1) % 4   # 0=Fire, 1=Earth, 2=Air, 3=Water

    def _step(start_sign: int, part: int) -> int:
        return ((start_sign - 1 + part) % 12) + 1

    # D2 Hora
    if is_odd:
        d2 = 5 if deg < 15.0 else 4
    else:
        d2 = 4 if deg < 15.0 else 5

    # D3 Drekkana
    d3_part = min(int(deg // 10.0), 2)
    d3 = _step(sign, d3_part * 4)

    # D4 Chaturthamsa
    d4_part = min(int(deg // 7.5), 3)
    d4 = _step(sign, d4_part * 3)

    # D7 Saptamsa
    d7_part = min(int(deg // (30.0 / 7.0)), 6)
    d7 = _step(sign if is_odd else _step(sign, 6), d7_part)

    # D9 Navamsa
    d9 = (int(lon // (30.0 / 9.0)) % 12) + 1

    # D10 Dasamsa
    d10_part = min(int(deg // 3.0), 9)
    d10 = _step(sign if is_odd else _step(sign, 8), d10_part)

    # D12 Dwadasamsa
    d12_part = min(int(deg // 2.5), 11)
    d12 = _step(sign, d12_part)

    # D16 Shodasamsa
    d16_part = min(int(deg // (30.0 / 16.0)), 15)
    d16_start = (1, 5, 9)[modality]
    d16 = _step(d16_start, d16_part)

    # D20 Vimsamsa
    d20_part = min(int(deg // 1.5), 19)
    d20_start = (1, 9, 5)[modality]
    d20 = _step(d20_start, d20_part)

    # D24 Siddhamsa
    d24_part = min(int(deg // 1.25), 23)
    d24 = _step(5 if is_odd else 4, d24_part)

    # D27 Bhamsa
    d27_part = min(int(deg // (30.0 / 27.0)), 26)
    d27_start = (1, 4, 7, 10)[element]
    d27 = _step(d27_start, d27_part)

    # D30 Trimsamsa (Parashari unequal segments)
    if is_odd:
        if deg < 5.0:
            d30 = 1
        elif deg < 10.0:
            d30 = 11
        elif deg < 18.0:
            d30 = 9
        elif deg < 25.0:
            d30 = 3
        else:
            d30 = 7
    else:
        if deg < 5.0:
            d30 = 2
        elif deg < 12.0:
            d30 = 6
        elif deg < 20.0:
            d30 = 12
        elif deg < 25.0:
            d30 = 10
        else:
            d30 = 8

    # D40 Khavedamsa
    d40_part = min(int(deg // 0.75), 39)
    d40 = _step(1 if is_odd else 7, d40_part)

    # D45 Akshavedamsa
    d45_part = min(int(deg // (30.0 / 45.0)), 44)
    d45_start = (1, 5, 9)[modality]
    d45 = _step(d45_start, d45_part)

    # D60 Shashtiamsa
    d60_part = min(int(deg // 0.5), 59)
    d60 = _step(sign, d60_part)

    return VargaPlanetPlacement(
        D1=sign, D2=d2, D3=d3, D4=d4, D7=d7, D9=d9, D10=d10, D12=d12,
        D16=d16, D20=d20, D24=d24, D27=d27, D30=d30, D40=d40, D45=d45, D60=d60,
    )


def _varga_dignity_score(
    planet_name: str,
    sign_idx: int,
    d1_planet_signs: dict[str, int],
) -> float:
    """Return BPHS Ch. 7 Vimsopaka score (out of 20.0) for a single Varga sign."""
    if planet_name == "Ascendant":
        return 15.0
    if sign_idx in OWN_SIGNS.get(planet_name, set()):
        return 20.0
    if EXALTATION_SIGN.get(planet_name) == sign_idx:
        return 20.0

    lord = RASHI_LORDS[sign_idx]
    if lord == planet_name:
        return 20.0

    nat = 0
    if lord in NATURAL_FRIENDS.get(planet_name, set()):
        nat = 1
    elif lord in NATURAL_ENEMIES.get(planet_name, set()):
        nat = -1

    # Temporary (Tatkalika) friendship in D1: 2,3,4,10,11,12 from planet
    temp = -1
    if planet_name in d1_planet_signs and lord in d1_planet_signs:
        dist = ((d1_planet_signs[lord] - d1_planet_signs[planet_name]) % 12) + 1
        if dist in {2, 3, 4, 10, 11, 12}:
            temp = 1

    comb = nat + temp
    if comb == 2:
        return 18.0  # Adhi Mitra
    if comb == 1:
        return 15.0  # Mitra
    if comb == 0:
        return 10.0  # Sama
    if comb == -1:
        return 7.0   # Satru
    return 5.0       # Adhi Satru


def _compute_vimsopaka(
    shodashvarga: dict[str, VargaPlanetPlacement],
    planets: dict[str, PlanetPosition],
) -> dict[str, VimsopakaStrength]:
    d1_signs = {name: p.sign_index for name, p in planets.items()}
    result: dict[str, VimsopakaStrength] = {}

    for p_name, varga in shodashvarga.items():
        if p_name == "Ascendant":
            continue
        v_dict = varga.model_dump()

        def _weighted(weights: dict[str, float]) -> float:
            total = sum(
                (w * _varga_dignity_score(p_name, v_dict[k], d1_signs)) / 20.0
                for k, w in weights.items()
            )
            return round(total, 2)

        result[p_name] = VimsopakaStrength(
            planet=p_name,
            shadvarga=_weighted(SHADVARGA_WEIGHTS),
            saptavarga=_weighted(SAPTAVARGA_WEIGHTS),
            dasavarga=_weighted(DASAVARGA_WEIGHTS),
            shodashvarga=_weighted(SHODASHVARGA_WEIGHTS),
        )
    return result


def _compute_shadbala(
    planets: dict[str, PlanetPosition],
    ascendant: PlanetPosition,
    shodashvarga: dict[str, VargaPlanetPlacement],
    jd_ut: float,
    local_dt: datetime,
    sunrise_jd: float | None,
    sunset_jd: float | None,
) -> dict[str, ShadbalaResult]:
    """Compute BPHS Ch. 27-28 Six-Fold Planetary Strength & Ishta/Kashta Bala."""
    d1_signs = {name: p.sign_index for name, p in planets.items()}
    sun = planets["Sun"]
    moon = planets["Moon"]
    results: dict[str, ShadbalaResult] = {}

    # 1st, 4th, 7th, 10th house cusps approximated from Lagna longitude
    lagna_lon = ascendant.longitude
    kendra_targets = {
        "Sun": _norm(lagna_lon + 270.0),      # 10th
        "Mars": _norm(lagna_lon + 270.0),     # 10th
        "Moon": _norm(lagna_lon + 90.0),      # 4th
        "Venus": _norm(lagna_lon + 90.0),     # 4th
        "Mercury": lagna_lon,                 # 1st
        "Jupiter": lagna_lon,                 # 1st
        "Saturn": _norm(lagna_lon + 180.0),   # 7th
    }

    # Day / Night fraction for Natonnata Bala
    is_day = True
    if sunrise_jd is not None and sunset_jd is not None:
        is_day = sunrise_jd <= jd_ut <= sunset_jd
    else:
        is_day = 6 <= local_dt.hour < 18

    local_minutes = local_dt.hour * 60 + local_dt.minute
    dist_from_midnight = abs(local_minutes - 0) if local_minutes <= 720 else (1440 - local_minutes)
    unnata_virupas = min(60.0, (dist_from_midnight / 720.0) * 60.0)

    # Paksha Bala from Moon-Sun elongation
    moon_sun_diff = _norm(moon.longitude - sun.longitude)
    paksha_raw = moon_sun_diff if moon_sun_diff <= 180.0 else (360.0 - moon_sun_diff)
    paksha_benefic = (paksha_raw / 180.0) * 60.0
    paksha_malefic = 60.0 - paksha_benefic
    is_waxing_moon = moon_sun_diff <= 180.0

    # Natural benefics vs malefics (Mercury benefic unless conjunct malefic)
    benefics = {"Jupiter", "Venus", "Mercury"}
    if is_waxing_moon:
        benefics.add("Moon")

    seven_planets = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")

    for p_name in seven_planets:
        p = planets[p_name]
        v = shodashvarga[p_name]

        # 1. Sthana Bala
        debil_deg = DEEP_DEBILITATION_DEG[p_name]
        uchcha_bala = (180.0 - _ang_dist(p.longitude, debil_deg)) / 3.0

        # Saptavargaja Bala (7 divisions)
        v7 = (v.D1, v.D2, v.D3, v.D7, v.D9, v.D12, v.D30)
        saptavargaja = sum(
            (_varga_dignity_score(p_name, s_idx, d1_signs) / 20.0) * 30.0
            for s_idx in v7
        ) / 2.0

        # Ojhayugmarasyamsa (Even for Moon/Venus, Odd for others in D1 & D9)
        wants_even = p_name in {"Moon", "Venus"}
        ojha = 0.0
        for s_idx in (v.D1, v.D9):
            is_even_sign = (s_idx % 2) == 0
            if is_even_sign == wants_even:
                ojha += 15.0

        # Kendradi Bala (Kendra=60, Panapara=30, Apoklima=15)
        h = p.whole_sign_house
        kendradi = 60.0 if h in {1, 4, 7, 10} else 30.0 if h in {2, 5, 8, 11} else 15.0

        # Drekkana Bala (Male Sun/Mars/Jup 1st, Female Moon/Venus 2nd, Neutral Merc/Sat 3rd)
        drek_part = int(p.degree_in_sign // 10.0)
        drekkana = 0.0
        if (p_name in {"Sun", "Mars", "Jupiter"} and drek_part == 0) or (
            p_name in {"Moon", "Venus"} and drek_part == 1
        ) or (p_name in {"Mercury", "Saturn"} and drek_part == 2):
            drekkana = 15.0

        sthana_bala = round(uchcha_bala + saptavargaja + ojha + kendradi + drekkana, 2)

        # 2. Dig Bala
        dig_bala = round(
            _ang_dist(p.longitude, _norm(kendra_targets[p_name] + 180.0)) / 3.0, 2
        )

        # 3. Kala Bala
        if p_name == "Mercury":
            natonnata = 60.0
        elif p_name in {"Sun", "Jupiter", "Venus"}:
            natonnata = unnata_virupas if is_day else (60.0 - unnata_virupas)
        else:
            natonnata = (60.0 - unnata_virupas) if is_day else unnata_virupas

        paksha = (paksha_benefic if p_name in benefics else paksha_malefic)
        if p_name == "Moon":
            paksha *= 2.0

        # Weekday ruler bonus (Dina Bala 45 Virupas)
        weekday_lords = ("Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun")
        # Python weekday(): Monday=0..Sunday=6
        dina_lord = weekday_lords[local_dt.weekday()]
        dina_bala = 45.0 if dina_lord == p_name else 0.0

        # Ayana Bala (northern vs southern declination proxy via tropical longitude)
        trop_approx = _norm(p.longitude + 24.0)
        decl_sin = math.sin(math.radians(trop_approx))
        if p_name in {"Sun", "Mars", "Jupiter", "Venus"}:
            ayana = 30.0 * (1.0 + decl_sin)
        elif p_name in {"Moon", "Saturn"}:
            ayana = 30.0 * (1.0 - decl_sin)
        else:
            ayana = 30.0
        if p_name == "Sun":
            ayana *= 2.0

        kala_bala = round(natonnata + paksha + dina_bala + ayana, 2)

        # 4. Cheshta Bala
        if p_name == "Sun":
            cheshta_bala = round(min(60.0, ayana / 2.0), 2)
        elif p_name == "Moon":
            cheshta_bala = round(paksha_benefic, 2)
        else:
            if p.is_retrograde:
                cheshta_bala = 60.0
            else:
                cheshta_bala = round(max(10.0, min(55.0, 30.0 + (p.speed_longitude * 15.0))), 2)

        # 5. Naisargika Bala
        naisargika_bala = NAISARGIKA_BALA[p_name]

        # 6. Drik Bala (Aspectual strength from BPHS Ch. 26)
        drik_sum = 0.0
        for other_name in seven_planets:
            if other_name == p_name:
                continue
            other = planets[other_name]
            arc = _norm(p.longitude - other.longitude)
            # Standard BPHS aspect intensity curve + special aspects
            aspect_val = 0.0
            if 30.0 <= arc < 60.0:
                aspect_val = (arc - 30.0) / 2.0
            elif 60.0 <= arc < 90.0:
                aspect_val = (arc - 60.0) + 15.0
            elif 90.0 <= arc < 120.0:
                aspect_val = 45.0 - (arc - 90.0) / 2.0
            elif 120.0 <= arc < 150.0:
                aspect_val = 30.0 - (arc - 120.0)
            elif 150.0 <= arc < 180.0:
                aspect_val = (arc - 150.0) * 2.0
            elif 180.0 <= arc <= 300.0:
                aspect_val = max(0.0, 60.0 - ((arc - 180.0) / 2.0))

            if other_name == "Saturn" and (60.0 <= arc <= 90.0 or 270.0 <= arc <= 300.0):
                aspect_val = max(aspect_val, 60.0)
            elif other_name == "Jupiter" and (120.0 <= arc <= 150.0 or 240.0 <= arc <= 270.0):
                aspect_val = max(aspect_val, 60.0)
            elif other_name == "Mars" and (90.0 <= arc <= 120.0 or 210.0 <= arc <= 240.0):
                aspect_val = max(aspect_val, 60.0)

            sign_factor = 0.25 if other_name in benefics else -0.25
            drik_sum += aspect_val * sign_factor
        drik_bala = round(drik_sum, 2)

        total_virupas = round(
            sthana_bala + dig_bala + kala_bala + cheshta_bala + naisargika_bala + drik_bala,
            2,
        )
        total_rupas = round(total_virupas / 60.0, 2)
        req = REQUIRED_SHADBALA_RUPAS[p_name]

        # BPHS Ch. 28 Ishta & Kashta Bala
        uchcha_rasmi = max(0.0, min(60.0, uchcha_bala))
        cheshta_rasmi = max(0.0, min(60.0, cheshta_bala))
        ishta = round(math.sqrt(uchcha_rasmi * cheshta_rasmi), 2)
        kashta = round(math.sqrt((60.0 - uchcha_rasmi) * (60.0 - cheshta_rasmi)), 2)

        results[p_name] = ShadbalaResult(
            planet=p_name,
            sthana_bala=sthana_bala,
            dig_bala=dig_bala,
            kala_bala=kala_bala,
            cheshta_bala=cheshta_bala,
            naisargika_bala=naisargika_bala,
            drik_bala=drik_bala,
            total_virupas=total_virupas,
            total_rupas=total_rupas,
            required_rupas=req,
            is_strong=total_rupas >= req,
            ishta_bala=ishta,
            kashta_bala=kashta,
        )

    return results


def _compute_upagrahas(
    sun_lon: float,
    lagna_sign_idx: int,
    jd_ut: float,
    latitude: float,
    longitude: float,
    local_dt: datetime,
    sunrise_jd: float | None,
    sunset_jd: float | None,
) -> dict[str, UpagrahaPosition]:
    """Compute BPHS Ch. 3 & 25 non-luminous sub-planets."""
    dhuma = _norm(sun_lon + 133.0 + (20.0 / 60.0))
    vyatipata = _norm(360.0 - dhuma)
    parivesha = _norm(vyatipata + 180.0)
    indrachapa = _norm(360.0 - parivesha)
    upaketu = _norm(indrachapa + 16.0 + (40.0 / 60.0))

    # Gulika (Mandi) using Saturn's 1/8th part of day/night
    # Day Saturn portions (0=Sun..6=Sat): [6,5,4,3,2,1,7] (1-indexed 8th parts)
    # Night Saturn portions: [2,1,7,6,5,4,3]
    py_wd_to_sun_idx = (local_dt.weekday() + 1) % 7  # 0=Sunday..6=Saturday
    day_parts = (6, 5, 4, 3, 2, 1, 7)
    night_parts = (2, 1, 7, 6, 5, 4, 3)

    if sunrise_jd is not None and sunset_jd is not None and sunset_jd > sunrise_jd:
        if jd_ut <= sunset_jd:
            span = sunset_jd - sunrise_jd
            part_idx = day_parts[py_wd_to_sun_idx]
            gulika_jd = sunrise_jd + (span * (part_idx - 1) / 8.0)
        else:
            next_sunrise = sunrise_jd + 1.0
            span = next_sunrise - sunset_jd
            part_idx = night_parts[py_wd_to_sun_idx]
            gulika_jd = sunset_jd + (span * (part_idx - 1) / 8.0)
    else:
        gulika_jd = jd_ut

    _, ascmc_gulika = swe.houses_ex(
        gulika_jd, latitude, longitude, b"O", swe.FLG_SIDEREAL
    )
    gulika_lon = _norm(float(ascmc_gulika[0]))

    # Pranapada (BPHS Ch. 3): Vighatis since sunrise (1 hr = 2.5 ghatis = 150 vighatis)
    hours_since_sr = ((jd_ut - sunrise_jd) * 24.0) if sunrise_jd else (local_dt.hour - 6.0)
    vighatis = max(0.0, hours_since_sr) * 150.0
    pp_offset = vighatis / 15.0 * 30.0
    sun_sign = int(sun_lon // 30.0) + 1
    modality = (sun_sign - 1) % 3
    if modality == 0:  # Movable -> from Sun
        pp_base = sun_lon
    elif modality == 1:  # Fixed -> 9th from Sun
        pp_base = _norm(sun_lon + 240.0)
    else:  # Dual -> 5th from Sun
        pp_base = _norm(sun_lon + 120.0)
    pranapada = _norm(pp_base + pp_offset)

    raw_upas = {
        "Dhuma": dhuma,
        "Vyatipata": vyatipata,
        "Parivesha": parivesha,
        "Indrachapa": indrachapa,
        "Upaketu": upaketu,
        "Gulika": gulika_lon,
        "Pranapada": pranapada,
    }

    out: dict[str, UpagrahaPosition] = {}
    for name, lon in raw_upas.items():
        s_idx = int(lon // 30.0) + 1
        out[name] = UpagrahaPosition(
            name=name,
            longitude=round(lon, 6),
            sign_index=s_idx,
            sign_name=RASHI_NAMES[s_idx - 1],
            whole_sign_house=((s_idx - lagna_sign_idx) % 12) + 1,
            formatted_degree=_format_deg_in_sign(lon),
        )
    return out


def _compute_bhava_padas(
    planets: dict[str, PlanetPosition],
    lagna_sign_idx: int,
) -> list[BhavaPadaItem]:
    """Compute BPHS Ch. 29-30 Arudha Padas (AL, A2..A12 / Upapada UL)."""
    padas: list[BhavaPadaItem] = []
    for h in range(1, 13):
        house_sign = ((lagna_sign_idx - 1 + (h - 1)) % 12) + 1
        lord = RASHI_LORDS[house_sign]
        lord_sign = planets[lord].sign_index
        dist_steps = (lord_sign - house_sign) % 12
        pada_sign = ((lord_sign - 1 + dist_steps) % 12) + 1

        # BPHS Ch. 29 exception: if Pada falls in 1st or 7th from the bhava, advance 10 signs
        rel = ((pada_sign - house_sign) % 12) + 1
        if rel in {1, 7}:
            pada_sign = ((pada_sign - 1 + 9) % 12) + 1

        code = "AL" if h == 1 else "UL" if h == 12 else f"A{h}"
        padas.append(
            BhavaPadaItem(
                house_number=h,
                code=code,
                sign_index=pada_sign,
                sign_name=RASHI_NAMES[pada_sign - 1],
                pada_house_from_lagna=((pada_sign - lagna_sign_idx) % 12) + 1,
            )
        )
    return padas


def _compute_chara_karakas(
    planets: dict[str, PlanetPosition],
) -> tuple[list[CharaKarakaItem], int, str]:
    """Compute BPHS Ch. 32 7 Chara Karakas & Karakamsa (D9 of Atmakaraka)."""
    seven = [
        planets[p] for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
    ]
    sorted_bodies = sorted(seven, key=lambda x: x.degree_in_sign, reverse=True)
    items: list[CharaKarakaItem] = []
    for idx, body in enumerate(sorted_bodies):
        code, full_name = CHARA_KARAKA_ORDER[idx]
        items.append(
            CharaKarakaItem(
                karaka_code=code,
                karaka_name=full_name,
                planet=body.name,
                degree_in_sign=body.degree_in_sign,
                navamsa_sign_index=body.navamsa_sign_index,
                navamsa_sign_name=body.navamsa_sign_name,
            )
        )
    ak = items[0]
    return items, ak.navamsa_sign_index, ak.navamsa_sign_name


def _compute_avasthas(
    planets: dict[str, PlanetPosition],
    ascendant: PlanetPosition,
    local_dt: datetime,
) -> dict[str, PlanetAvasthaState]:
    """Compute BPHS Ch. 45 Baladi, Jagradadi, Deeptadi, Lajjitadi & Sayanadi states."""
    sun = planets["Sun"]
    moon = planets["Moon"]
    saturn = planets["Saturn"]
    rahu = planets["Rahu"]
    ketu = planets["Ketu"]
    jupiter = planets["Jupiter"]
    mars = planets["Mars"]

    # Ghati since sunrise (approx 6:00 AM -> 2.5 ghatis/hr)
    ghati = max(1, int(((local_dt.hour - 6.0) % 24.0) * 2.5) + 1)
    janma_nak = moon.nakshatra.index
    lagna_rasi = ascendant.sign_index

    baladi_odd = ("Bala (Infant)", "Kumara (Youth)", "Yuva (Adolescent)", "Vriddha (Old)", "Mrita (Dead)")
    baladi_even = tuple(reversed(baladi_odd))

    avasthas: dict[str, PlanetAvasthaState] = {}
    for p_name, p in planets.items():
        # Baladi
        part = min(int(p.degree_in_sign // 6.0), 4)
        baladi = baladi_odd[part] if (p.sign_index % 2 == 1) else baladi_even[part]

        # Jagradadi
        if p.dignity in {"exalted", "own_sign", "moolatrikona"}:
            jagradadi = "Jagrat (Awake)"
        elif p.dignity in {"friend", "neutral"}:
            jagradadi = "Swapna (Dreaming)"
        else:
            jagradadi = "Sushupta (Sleeping)"

        # Deeptadi
        if p.dignity == "exalted":
            deeptadi = "Deepta"
        elif p.dignity in {"own_sign", "moolatrikona"}:
            deeptadi = "Swastha"
        elif p.dignity == "friend":
            deeptadi = "Mudita"
        elif p.dignity == "neutral":
            deeptadi = "Shanta"
        elif p.dignity == "debilitated":
            deeptadi = "Dina"
        elif p.is_combust:
            deeptadi = "Vikala"
        elif p.dignity == "enemy":
            deeptadi = "Dukhita"
        else:
            deeptadi = "Shanta"

        # Lajjitadi (multiple can apply simultaneously per BPHS Ch. 45)
        lajjitadi: list[str] = []
        if p.whole_sign_house == 5 and any(
            planets[m].sign_index == p.sign_index
            for m in ("Sun", "Mars", "Saturn", "Rahu", "Ketu")
            if m != p_name
        ):
            lajjitadi.append("Lajjita")
        if p.dignity in {"exalted", "moolatrikona"}:
            lajjitadi.append("Garvita")
        if p.dignity == "enemy" or (p_name != "Saturn" and saturn.sign_index == p.sign_index):
            lajjitadi.append("Kshudita")
        if p.sign_index in {4, 8, 12} and any(
            ((p.sign_index - planets[m].sign_index) % 12) + 1 in {1, 7}
            for m in ("Sun", "Mars", "Saturn", "Rahu", "Ketu")
            if m != p_name
        ):
            lajjitadi.append("Trushita")
        if p.dignity == "friend" or (p_name != "Jupiter" and jupiter.sign_index == p.sign_index):
            lajjitadi.append("Mudita")
        if p_name != "Sun" and sun.sign_index == p.sign_index and (
            mars.sign_index == p.sign_index or saturn.sign_index == p.sign_index or rahu.sign_index == p.sign_index or ketu.sign_index == p.sign_index
        ):
            lajjitadi.append("Kshobhita")
        if not lajjitadi:
            lajjitadi.append("Balanced")

        # Sayanadi (BPHS Ch. 45 exact mathematical formula)
        c_val = p.nakshatra.index
        p_idx = PLANET_SAYANA_INDEX[p_name]
        a_val = p.navamsa_house
        s_rem = ((c_val * p_idx * a_val) + janma_nak + ghati + lagna_rasi) % 12
        sayanadi = SAYANADI_NAMES[(s_rem - 1) % 12]

        avasthas[p_name] = PlanetAvasthaState(
            planet=p_name,
            baladi=baladi,
            jagradadi=jagradadi,
            deeptadi=deeptadi,
            lajjitadi=lajjitadi,
            sayanadi=sayanadi,
        )
    return avasthas


def _compute_lagna_functional_profile(lagna_sign_idx: int) -> LagnaFunctionalProfile:
    """Compute BPHS Ch. 34 functional benefics, malefics, Yogakarakas & Marakas."""
    lagna_name = RASHI_NAMES[lagna_sign_idx - 1]
    planet_houses: dict[str, list[int]] = {
        p: [] for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
    }
    for h in range(1, 13):
        s_idx = ((lagna_sign_idx - 1 + (h - 1)) % 12) + 1
        lord = RASHI_LORDS[s_idx]
        planet_houses[lord].append(h)

    yogakarakas: list[str] = []
    benefics: list[str] = []
    malefics: list[str] = []
    marakas: list[str] = []

    kendras = {4, 7, 10}
    trikonas = {1, 5, 9}
    trik_lords = {3, 6, 11}

    for p, houses in planet_houses.items():
        h_set = set(houses)
        if h_set & {2, 7}:
            marakas.append(p)
        if (h_set & kendras) and (h_set & {5, 9}):
            yogakarakas.append(p)
            benefics.append(p)
        elif h_set & trikonas:
            benefics.append(p)
        elif h_set & trik_lords and not (h_set & trikonas):
            malefics.append(p)
        else:
            # Pure Kendra lords or 2nd/12th lords
            if p in {"Jupiter", "Venus", "Mercury", "Moon"} and (h_set & kendras):
                malefics.append(p)  # Kendradhipati context
            elif p in {"Sun", "Mars", "Saturn"} and (h_set & kendras):
                benefics.append(p)

    return LagnaFunctionalProfile(
        lagna_sign=lagna_name,
        yogakarakas=yogakarakas,
        functional_benefics=benefics,
        functional_malefics=malefics,
        maraka_planets=marakas,
    )


def compute_bphs_extended(
    planets: dict[str, PlanetPosition],
    ascendant: PlanetPosition,
    jd_ut: float,
    latitude: float,
    longitude: float,
    local_dt: datetime,
    sunrise_jd: float | None,
    sunset_jd: float | None,
) -> BPHSExtendedData:
    """Compute all deterministic BPHS Vol. 1 chart parameters."""
    shodashvarga: dict[str, VargaPlanetPlacement] = {
        "Ascendant": compute_shodashvarga_signs(ascendant.longitude)
    }
    for p_name, p in planets.items():
        shodashvarga[p_name] = compute_shodashvarga_signs(p.longitude)

    vimsopaka = _compute_vimsopaka(shodashvarga, planets)
    shadbala = _compute_shadbala(
        planets=planets,
        ascendant=ascendant,
        shodashvarga=shodashvarga,
        jd_ut=jd_ut,
        local_dt=local_dt,
        sunrise_jd=sunrise_jd,
        sunset_jd=sunset_jd,
    )
    upagrahas = _compute_upagrahas(
        sun_lon=planets["Sun"].longitude,
        lagna_sign_idx=ascendant.sign_index,
        jd_ut=jd_ut,
        latitude=latitude,
        longitude=longitude,
        local_dt=local_dt,
        sunrise_jd=sunrise_jd,
        sunset_jd=sunset_jd,
    )
    bhava_padas = _compute_bhava_padas(planets, ascendant.sign_index)
    chara_karakas, k_idx, k_name = _compute_chara_karakas(planets)
    avasthas = _compute_avasthas(planets, ascendant, local_dt)

    bhava_lords: list[BhavaLordPlacement] = []
    for h in range(1, 13):
        h_sign = ((ascendant.sign_index - 1 + (h - 1)) % 12) + 1
        lord_name = RASHI_LORDS[h_sign]
        lord_pos = planets[lord_name]
        bhava_lords.append(
            BhavaLordPlacement(
                lord_house=h,
                lord_planet=lord_name,
                placed_house=lord_pos.whole_sign_house,
                placed_sign_name=lord_pos.sign_name,
                dignity=lord_pos.dignity,
            )
        )

    functional_profile = _compute_lagna_functional_profile(ascendant.sign_index)

    return BPHSExtendedData(
        shodashvarga=shodashvarga,
        vimsopaka_bala=vimsopaka,
        shadbala=shadbala,
        upagrahas=upagrahas,
        bhava_padas=bhava_padas,
        chara_karakas=chara_karakas,
        karakamsa_sign_index=k_idx,
        karakamsa_sign_name=k_name,
        avasthas=avasthas,
        bhava_lord_placements=bhava_lords,
        lagna_functional_profile=functional_profile,
    )


def detect_extended_bphs_yogas(
    planets: dict[str, PlanetPosition],
    ascendant: PlanetPosition,
) -> list[YogaDetectionResult]:
    """Detect Lunar, Solar, Nabhasa, Raja, Dhana, and Classical Yogas per BPHS Ch. 35-42."""
    yogas: list[YogaDetectionResult] = []
    sun = planets["Sun"]
    moon = planets["Moon"]
    five = [planets[p] for p in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")]
    seven = [sun, moon, *five]

    # 1. Lunar Yogas (Ch. 37): Sunapha, Anapha, Duradhura, Kemadruma, Chandra Adhi
    second_from_moon = [p.name for p in five if ((p.sign_index - moon.sign_index) % 12) + 1 == 2]
    twelfth_from_moon = [p.name for p in five if ((p.sign_index - moon.sign_index) % 12) + 1 == 12]
    sunapha = bool(second_from_moon) and not twelfth_from_moon
    anapha = bool(twelfth_from_moon) and not second_from_moon
    duradhura = bool(second_from_moon) and bool(twelfth_from_moon)

    moon_kendra_occupied = any(
        ((p.sign_index - moon.sign_index) % 12) + 1 in {1, 4, 7, 10} and p.sign_index != moon.sign_index
        for p in five
    ) or any(
        p.whole_sign_house in {1, 4, 7, 10} and p.name != "Moon" for p in five
    )
    kemadruma = (not second_from_moon) and (not twelfth_from_moon) and (not moon_kendra_occupied)

    for code, name, skt, present, cat, desc in (
        ("SUNAPHA_YOGA", "Sunapha Yoga", "सुनफा योग", sunapha, "auspicious", f"Planets in 2nd from Moon: {second_from_moon}"),
        ("ANAPHA_YOGA", "Anapha Yoga", "अनफा योग", anapha, "auspicious", f"Planets in 12th from Moon: {twelfth_from_moon}"),
        ("DURADHURA_YOGA", "Duradhura Yoga", "दुरधुरा योग", duradhura, "auspicious", f"Planets flanking Moon (2nd: {second_from_moon}, 12th: {twelfth_from_moon})"),
        ("KEMADRUMA_YOGA", "Kemadruma Yoga", "केमद्रुम योग", kemadruma, "dosha", "2nd and 12th from Moon unoccupied without Kendra cancellation"),
    ):
        yogas.append(
            YogaDetectionResult(
                code=code, name=name, sanskrit_name=skt, category=cat,  # type: ignore[arg-type]
                is_present=present, severity="moderate" if present else "none",
                involved_planets=["Moon"], houses_involved=[moon.whole_sign_house], details=desc,
            )
        )

    # 2. Solar Yogas (Ch. 38): Vesi, Vosi, Ubhayachari
    second_sun = [p.name for p in five if ((p.sign_index - sun.sign_index) % 12) + 1 == 2]
    twelfth_sun = [p.name for p in five if ((p.sign_index - sun.sign_index) % 12) + 1 == 12]
    vesi = bool(second_sun) and not twelfth_sun
    vosi = bool(twelfth_sun) and not second_sun
    ubhayachari = bool(second_sun) and bool(twelfth_sun)

    for code, name, skt, present, desc in (
        ("VESI_YOGA", "Vesi Yoga", "वेशि योग", vesi, f"Planets in 2nd from Sun: {second_sun}"),
        ("VOSI_YOGA", "Vosi Yoga", "वोशि योग", vosi, f"Planets in 12th from Sun: {twelfth_sun}"),
        ("UBHAYACHARI_YOGA", "Ubhayachari Yoga", "उभयचारी योग", ubhayachari, f"Planets flanking Sun (2nd: {second_sun}, 12th: {twelfth_sun})"),
    ):
        yogas.append(
            YogaDetectionResult(
                code=code, name=name, sanskrit_name=skt, category="auspicious",
                is_present=present, severity="moderate" if present else "none",
                involved_planets=["Sun"], houses_involved=[sun.whole_sign_house], details=desc,
            )
        )

    # 3. Nabhasa Asraya Yogas (Rajju, Musala, Nala) & Sankhya Yogas (Ch. 35)
    modalities = {(p.sign_index - 1) % 3 for p in seven}
    occupied_signs = {p.sign_index for p in seven}
    sign_count = len(occupied_signs)

    yogas.append(
        YogaDetectionResult(
            code="RAJJU_YOGA", name="Rajju Yoga", sanskrit_name="रज्जु योग", category="auspicious",
            is_present=(modalities == {0}), severity="moderate" if modalities == {0} else "none",
            involved_planets=[p.name for p in seven], details="All 7 classical planets in Movable signs.",
        )
    )
    yogas.append(
        YogaDetectionResult(
            code="MUSALA_YOGA", name="Musala Yoga", sanskrit_name="मुसल योग", category="auspicious",
            is_present=(modalities == {1}), severity="moderate" if modalities == {1} else "none",
            involved_planets=[p.name for p in seven], details="All 7 classical planets in Fixed signs.",
        )
    )
    yogas.append(
        YogaDetectionResult(
            code="NALA_YOGA", name="Nala Yoga", sanskrit_name="नल योग", category="auspicious",
            is_present=(modalities == {2}), severity="moderate" if modalities == {2} else "none",
            involved_planets=[p.name for p in seven], details="All 7 classical planets in Dual signs.",
        )
    )

    sankhya_map = {
        1: ("GOLA_YOGA", "Gola Yoga", "गोल योग"),
        2: ("YUGA_YOGA", "Yuga Yoga", "युग योग"),
        3: ("SOOLA_YOGA", "Soola Yoga", "शूल योग"),
        4: ("KEDARA_YOGA", "Kedara Yoga", "केदार योग"),
        5: ("PASA_YOGA", "Pasa Yoga", "पाश योग"),
        6: ("DAMA_YOGA", "Dama Yoga", "दाम योग"),
        7: ("VEENA_YOGA", "Veena Yoga", "वीणा योग"),
    }
    if sign_count in sankhya_map:
        s_code, s_name, s_skt = sankhya_map[sign_count]
        yogas.append(
            YogaDetectionResult(
                code=s_code, name=s_name, sanskrit_name=s_skt, category="auspicious",
                is_present=True, severity="moderate",
                involved_planets=[p.name for p in seven],
                details=f"All 7 classical planets occupy {sign_count} distinct Rashis (Nabhasa Sankhya Yoga).",
            )
        )

    # 4. Raja Yoga (Kendra & Trikona lord conjunction or mutual sign exchange) (Ch. 39)
    house_lords = {
        h: RASHI_LORDS[((ascendant.sign_index - 1 + (h - 1)) % 12) + 1]
        for h in range(1, 13)
    }
    kendra_lords = {house_lords[h] for h in (1, 4, 7, 10)}
    trikona_lords = {house_lords[h] for h in (1, 5, 9)}
    raja_pairs: list[str] = []
    for kl in kendra_lords:
        for tl in trikona_lords:
            if kl == tl:
                raja_pairs.append(f"{kl} (Yogakaraka)")
            elif planets[kl].sign_index == planets[tl].sign_index:
                raja_pairs.append(f"{kl}+{tl} (conjunct in {planets[kl].sign_name})")
    yogas.append(
        YogaDetectionResult(
            code="RAJA_YOGA", name="Parashari Raja Yoga", sanskrit_name="राज योग", category="auspicious",
            is_present=bool(raja_pairs), severity="high" if raja_pairs else "none",
            involved_planets=sorted(kendra_lords | trikona_lords),
            details="; ".join(sorted(set(raja_pairs))) if raja_pairs else "No direct Kendra-Trikona lord conjunction.",
        )
    )

    # 5. Dhana Yoga (2nd/11th lords linked with 5th/9th/1st lords) (Ch. 41)
    wealth_lords = {house_lords[2], house_lords[11]}
    trine_lords = {house_lords[1], house_lords[5], house_lords[9]}
    dhana_pairs: list[str] = []
    for wl in wealth_lords:
        for tl in trine_lords:
            if wl == tl or planets[wl].sign_index == planets[tl].sign_index:
                dhana_pairs.append(f"{wl} & {tl}")
    yogas.append(
        YogaDetectionResult(
            code="DHANA_YOGA", name="Dhana Yoga", sanskrit_name="धन योग", category="auspicious",
            is_present=bool(dhana_pairs), severity="high" if dhana_pairs else "none",
            involved_planets=sorted(wealth_lords | trine_lords),
            details="; ".join(sorted(set(dhana_pairs))) if dhana_pairs else "No direct 2nd/11th and 1st/5th/9th lord conjunction.",
        )
    )

    return yogas
