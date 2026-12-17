"""Location Search Endpoint resolving Indian Villages, Towns, Cities & Timezones."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Query

from app.services.location_service import LocationResult, LocationService

router = APIRouter(prefix="/locations", tags=["Locations"])


@router.get("/search", response_model=list[LocationResult])
async def search_locations(
    q: Annotated[str, Query(min_length=1, max_length=120)] = "",
    limit: Annotated[int, Query(ge=1, le=25)] = 12,
) -> list[LocationResult]:
    """Search any village, tehsil, district, town, PIN code, or city in India and worldwide."""
    return await LocationService.search(query=q, limit=limit)
