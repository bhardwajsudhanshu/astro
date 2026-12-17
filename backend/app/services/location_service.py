"""All-India & Worldwide Village, Town, Tehsil & City Geocoding Service."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Final
from zoneinfo import ZoneInfo

import httpx
from pydantic import BaseModel

from app.core.redis_client import cache_get_json, cache_set_json

logger = logging.getLogger(__name__)


class LocationResult(BaseModel):
    """Normalized place result compatible with web & mobile birth pickers."""

    name: str
    place_type: str = "city"
    latitude: float
    longitude: float
    timezone_offset: float
    timezone_name: str
    country_code: str = "IN"


COUNTRY_TZ_DEFAULTS: Final[dict[str, tuple[str, float]]] = {
    "in": ("Asia/Kolkata", 5.5),
    "np": ("Asia/Kathmandu", 5.75),
    "pk": ("Asia/Karachi", 5.0),
    "bd": ("Asia/Dhaka", 6.0),
    "lk": ("Asia/Colombo", 5.5),
    "bt": ("Asia/Thimphu", 6.0),
    "ae": ("Asia/Dubai", 4.0),
    "sa": ("Asia/Riyadh", 3.0),
    "sg": ("Asia/Singapore", 8.0),
    "my": ("Asia/Kuala_Lumpur", 8.0),
    "gb": ("Europe/London", 0.0),
    "uk": ("Europe/London", 0.0),
    "de": ("Europe/Berlin", 1.0),
    "fr": ("Europe/Paris", 1.0),
    "jp": ("Asia/Tokyo", 9.0),
    "au": ("Australia/Sydney", 10.0),
    "us": ("America/New_York", -5.0),
    "ca": ("America/Toronto", -5.0),
}

OFFLINE_GAZETTEER: Final[tuple[LocationResult, ...]] = (
    LocationResult(name="New Delhi, Delhi, India", place_type="city", latitude=28.6139, longitude=77.2090, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Mumbai, Maharashtra, India", place_type="city", latitude=19.0760, longitude=72.8777, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Bengaluru, Karnataka, India", place_type="city", latitude=12.9716, longitude=77.5946, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Hyderabad, Telangana, India", place_type="city", latitude=17.3850, longitude=78.4867, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Chennai, Tamil Nadu, India", place_type="city", latitude=13.0827, longitude=80.2707, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Kolkata, West Bengal, India", place_type="city", latitude=22.5726, longitude=88.3639, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Pune, Maharashtra, India", place_type="city", latitude=18.5204, longitude=73.8567, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Ahmedabad, Gujarat, India", place_type="city", latitude=23.0225, longitude=72.5714, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Jaipur, Rajasthan, India", place_type="city", latitude=26.9124, longitude=75.7873, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Lucknow, Uttar Pradesh, India", place_type="city", latitude=26.8467, longitude=80.9462, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Kanpur, Uttar Pradesh, India", place_type="city", latitude=26.4499, longitude=80.3319, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Varanasi, Uttar Pradesh, India", place_type="city", latitude=25.3176, longitude=82.9739, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Prayagraj, Uttar Pradesh, India", place_type="city", latitude=25.4358, longitude=81.8463, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Agra, Uttar Pradesh, India", place_type="city", latitude=27.1767, longitude=78.0081, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Ayodhya, Uttar Pradesh, India", place_type="city", latitude=26.7922, longitude=82.1998, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Gorakhpur, Uttar Pradesh, India", place_type="city", latitude=26.7606, longitude=83.3732, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Patna, Bihar, India", place_type="city", latitude=25.5941, longitude=85.1376, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Indore, Madhya Pradesh, India", place_type="city", latitude=22.7196, longitude=75.8577, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Bhopal, Madhya Pradesh, India", place_type="city", latitude=23.2599, longitude=77.4126, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Ujjain, Madhya Pradesh, India", place_type="city", latitude=23.1765, longitude=75.7885, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Surat, Gujarat, India", place_type="city", latitude=21.1702, longitude=72.8311, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Nagpur, Maharashtra, India", place_type="city", latitude=21.1458, longitude=79.0882, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Chandigarh, India", place_type="city", latitude=30.7333, longitude=76.7794, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Guwahati, Assam, India", place_type="city", latitude=26.1445, longitude=91.7362, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Bhubaneswar, Odisha, India", place_type="city", latitude=20.2961, longitude=85.8245, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Kochi, Kerala, India", place_type="city", latitude=9.9312, longitude=76.2673, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Ranchi, Jharkhand, India", place_type="city", latitude=23.3441, longitude=85.3096, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Dehradun, Uttarakhand, India", place_type="city", latitude=30.3165, longitude=78.0322, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Shimla, Himachal Pradesh, India", place_type="city", latitude=31.1048, longitude=77.1734, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Srinagar, Jammu & Kashmir, India", place_type="city", latitude=34.0837, longitude=74.7973, timezone_offset=5.5, timezone_name="Asia/Kolkata"),
    LocationResult(name="Kathmandu, Nepal", place_type="city", latitude=27.7172, longitude=85.3240, timezone_offset=5.75, timezone_name="Asia/Kathmandu", country_code="NP"),
    LocationResult(name="London, UK", place_type="city", latitude=51.5074, longitude=-0.1278, timezone_offset=0.0, timezone_name="Europe/London", country_code="GB"),
    LocationResult(name="New York, USA", place_type="city", latitude=40.7128, longitude=-74.0060, timezone_offset=-5.0, timezone_name="America/New_York", country_code="US"),
    LocationResult(name="Dubai, UAE", place_type="city", latitude=25.2048, longitude=55.2708, timezone_offset=4.0, timezone_name="Asia/Dubai", country_code="AE"),
    LocationResult(name="Singapore", place_type="city", latitude=1.3521, longitude=103.8198, timezone_offset=8.0, timezone_name="Asia/Singapore", country_code="SG"),
)


def _offset_from_tz_name(tz_name: str, fallback_lon: float, fallback_offset: float | None = None) -> float:
    try:
        offset = ZoneInfo(tz_name).utcoffset(datetime.now(timezone.utc))
        if offset is not None:
            return round(offset.total_seconds() / 3600.0, 2)
    except Exception:
        pass
    if fallback_offset is not None:
        return fallback_offset
    if tz_name == "Asia/Kolkata":
        return 5.5
    if tz_name == "Asia/Kathmandu":
        return 5.75
    return round((fallback_lon / 15.0) * 2.0) / 2.0


def _format_nominatim_name(item: dict) -> str:
    addr = item.get("address") or {}
    parts: list[str] = []
    primary = (
        addr.get("village")
        or addr.get("hamlet")
        or addr.get("town")
        or addr.get("city")
        or addr.get("suburb")
        or addr.get("municipality")
        or item.get("name")
    )
    if primary:
        parts.append(str(primary))
    district = addr.get("state_district") or addr.get("county")
    if district and str(district) not in parts:
        parts.append(str(district))
    state = addr.get("state")
    if state and str(state) not in parts:
        parts.append(str(state))
    country = addr.get("country")
    if country and str(country) not in parts:
        parts.append(str(country))
    if parts:
        return ", ".join(parts)
    return str(item.get("display_name", "Unknown Place"))


def _resolve_tz_for_coords(
    country_code: str,
    lat: float,
    lon: float,
    explicit_tz: str | None = None,
) -> tuple[str, float]:
    cc = (country_code or "").lower()
    if cc in COUNTRY_TZ_DEFAULTS:
        default_tz, default_off = COUNTRY_TZ_DEFAULTS[cc]
        if explicit_tz:
            return explicit_tz, _offset_from_tz_name(explicit_tz, lon, default_off)
        return default_tz, _offset_from_tz_name(default_tz, lon, default_off)
    if explicit_tz:
        return explicit_tz, _offset_from_tz_name(explicit_tz, lon)
    if 6.0 <= lat <= 37.5 and 68.0 <= lon <= 97.5:
        return "Asia/Kolkata", 5.5
    est_off = round((lon / 15.0) * 2.0) / 2.0
    return "UTC", est_off


class LocationService:
    """Queries OpenStreetMap Nominatim + Open-Meteo with Redis caching."""

    @staticmethod
    async def search(query: str, limit: int = 12) -> list[LocationResult]:
        cleaned = " ".join(query.strip().split())
        if len(cleaned) < 2:
            return list(OFFLINE_GAZETTEER[:limit])

        cache_key = f"loc_search_v2:{cleaned.lower()}:{limit}"
        cached = await cache_get_json(cache_key)
        if cached and isinstance(cached.get("results"), list):
            return [LocationResult.model_validate(item) for item in cached["results"]]

        async def _fetch_nominatim(in_only: bool) -> list[dict]:
            params: dict[str, str | int] = {
                "q": cleaned,
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": 10,
                "accept-language": "en",
            }
            if in_only:
                params["countrycodes"] = "in"
            try:
                async with httpx.AsyncClient(timeout=5.5) as client:
                    resp = await client.get(
                        "https://nominatim.openstreetmap.org/search",
                        params=params,
                        headers={"User-Agent": "AstroAI-VedicApp/1.0 (astroai@localhost)"},
                    )
                if resp.status_code == 200 and isinstance(resp.json(), list):
                    return resp.json()
            except Exception as exc:
                logger.warning("Nominatim lookup failed (in_only=%s): %s", in_only, exc)
            return []

        async def _fetch_open_meteo() -> list[dict]:
            try:
                async with httpx.AsyncClient(timeout=4.5) as client:
                    resp = await client.get(
                        "https://geocoding-api.open-meteo.com/v1/search",
                        params={
                            "name": cleaned,
                            "count": 10,
                            "language": "en",
                            "format": "json",
                        },
                    )
                if resp.status_code == 200:
                    return list(resp.json().get("results") or [])
            except Exception as exc:
                logger.warning("Open-Meteo geocoding failed: %s", exc)
            return []

        nom_in, om_global = await asyncio.gather(
            _fetch_nominatim(in_only=True),
            _fetch_open_meteo(),
        )
        # If query has few Indian hits (e.g. searching London, Paris, Kathmandu, etc.), also check Nominatim global
        nom_global: list[dict] = []
        if len(nom_in) < 3 and len(om_global) < 3:
            nom_global = await _fetch_nominatim(in_only=False)

        settlement_types = {
            "village", "hamlet", "town", "city", "suburb", "quarter",
            "neighbourhood", "municipality", "county", "state_district",
            "administrative", "postcode", "isolated_dwelling",
        }

        combined: list[LocationResult] = []
        seen_coords: set[tuple[float, float]] = set()
        seen_names: set[str] = set()

        def _push(res: LocationResult) -> None:
            coord_key = (round(res.latitude, 2), round(res.longitude, 2))
            name_key = res.name.lower()
            if coord_key in seen_coords or name_key in seen_names:
                return
            seen_coords.add(coord_key)
            seen_names.add(name_key)
            combined.append(res)

        # 1. Instant offline prefix/substring matches first if exact match
        q_low = cleaned.lower()
        for off in OFFLINE_GAZETTEER:
            if q_low in off.name.lower():
                _push(off)

        # 2. Nominatim Indian villages/towns/cities/tehsils
        for item in nom_in + nom_global:
            addresstype = str(item.get("addresstype") or item.get("type") or "").lower()
            cls = str(item.get("class") or "").lower()
            if cls not in ("place", "boundary", "") and addresstype not in settlement_types:
                continue
            formatted = _format_nominatim_name(item)
            if q_low.split()[0] not in formatted.lower() and not q_low.isdigit():
                continue
            try:
                lat = float(item["lat"])
                lon = float(item["lon"])
            except (KeyError, ValueError, TypeError):
                continue
            addr = item.get("address") or {}
            cc = str(addr.get("country_code") or "in").upper()
            tz_name, tz_off = _resolve_tz_for_coords(cc, lat, lon)
            _push(
                LocationResult(
                    name=formatted,
                    place_type=addresstype or "place",
                    latitude=round(lat, 4),
                    longitude=round(lon, 4),
                    timezone_offset=tz_off,
                    timezone_name=tz_name,
                    country_code=cc,
                )
            )

        # 3. Open-Meteo global settlements (great for exact IANA timezone names worldwide)
        for om in om_global:
            try:
                lat = float(om["latitude"])
                lon = float(om["longitude"])
            except (KeyError, ValueError, TypeError):
                continue
            cc = str(om.get("country_code") or "").upper()
            tz_explicit = str(om.get("timezone") or "") or None
            tz_name, tz_off = _resolve_tz_for_coords(cc, lat, lon, explicit_tz=tz_explicit)
            pieces = [om.get("name"), om.get("admin2"), om.get("admin1"), om.get("country")]
            unique_pieces: list[str] = []
            for pc in pieces:
                if pc and str(pc) not in unique_pieces:
                    unique_pieces.append(str(pc))
            _push(
                LocationResult(
                    name=", ".join(unique_pieces),
                    place_type=str(om.get("feature_code") or "city"),
                    latitude=round(lat, 4),
                    longitude=round(lon, 4),
                    timezone_offset=tz_off,
                    timezone_name=tz_name,
                    country_code=cc or "IN",
                )
            )

        trimmed = combined[:limit]
        if trimmed:
            await cache_set_json(
                cache_key,
                {"results": [r.model_dump(mode="json") for r in trimmed]},
                ttl_seconds=604800,
            )
        return trimmed
