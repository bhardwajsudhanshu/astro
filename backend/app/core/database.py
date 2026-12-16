"""Async SQLAlchemy database engine, session management, and declarative Base."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncAttrs,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


DEFAULT_DATABASE_URL = (
    "postgresql+asyncpg://astroai:astroai_secret@localhost:5432/astroai_db"
)


class Base(AsyncAttrs, DeclarativeBase):
    """Base declarative class for all AstroAI ORM models."""


def get_database_url() -> str:
    """Resolve the async PostgreSQL connection URL from environment variables."""
    return os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)


engine: AsyncEngine = create_async_engine(
    get_database_url(),
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    pool_pre_ping=True,
    pool_size=20,
    max_overflow=10,
)

AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session for FastAPI dependency injection."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
