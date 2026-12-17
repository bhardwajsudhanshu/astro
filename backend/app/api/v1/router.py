"""Top-level API v1 router combining all AstroAI domain endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    chat,
    kundli,
    locations,
    numerology,
    palmistry,
    payments,
    profiles,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(locations.router)
api_router.include_router(profiles.router)
api_router.include_router(kundli.router)
api_router.include_router(palmistry.router)
api_router.include_router(numerology.router)
api_router.include_router(chat.router)
api_router.include_router(payments.router)
