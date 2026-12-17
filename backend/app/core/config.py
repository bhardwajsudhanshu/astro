"""Centralized Pydantic Settings configuration for AstroAI backend."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "AstroAI API"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # PostgreSQL & Redis
    DATABASE_URL: str = (
        "postgresql+asyncpg://astroai:astroai_secret@localhost:5432/astroai_db"
    )
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT & Cookie Auth (Shared across Flutter Mobile & Next.js Web)
    JWT_SECRET_KEY: str = Field(
        default="change-me-in-production-use-64-char-cryptographic-secret",
        min_length=16,
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    ACCESS_COOKIE_NAME: str = "astroai_access_token"
    REFRESH_COOKIE_NAME: str = "astroai_refresh_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    COOKIE_DOMAIN: str | None = None

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8080",
    ]

    # Swiss Ephemeris
    SWISSEPH_EPHE_PATH: str | None = None

    # Google Gemini via Vertex AI Service Account JSON (Primary for ALL AI workloads)
    GEMINI_SERVICE_ACCOUNT_JSON_PATH: str | None = None
    GEMINI_VERTEX_PROJECT_ID: str | None = None
    GEMINI_VERTEX_LOCATION: str = "us-central1"
    GEMINI_API_KEY: str = ""

    GEMINI_MODEL_KUNDLI: str = "gemini-2.5-pro"
    GEMINI_MODEL_PALMISTRY: str = "gemini-2.5-flash"
    GEMINI_MODEL_CHAT: str = "gemini-2.5-flash"
    GEMINI_MODEL_CHAT_FALLBACK: str = "gemini-2.5-pro"

    # Optional OpenAI fallback (unused when left empty)
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL_CHAT: str = "gpt-4o-mini"
    OPENAI_MODEL_STRUCTURED_FALLBACK: str = "gpt-4o"

    # AI Router Resilience
    AI_REQUEST_TIMEOUT_SECONDS: float = 45.0
    CHAT_CREDIT_COST: int = 1

    # Storage for Palm Uploads
    UPLOAD_DIR: str = "uploads"
    PUBLIC_BASE_URL: str = "http://localhost:8000"

    # Payments (Razorpay & RevenueCat)
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""
    REVENUECAT_WEBHOOK_AUTH_TOKEN: str = ""

    # Email Delivery (SMTP for Password Reset & Notifications)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True
    PASSWORD_RESET_CODE_TTL_SECONDS: int = 600


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached singleton Settings instance."""
    return Settings()
