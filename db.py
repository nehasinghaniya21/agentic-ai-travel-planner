from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Integer, Text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _default_database_url() -> str:
    """
    Prefer Postgres in production via DATABASE_URL, but keep a safe local fallback.
    """
    url = os.getenv("DATABASE_URL")
    if url:
        # Allow either sync or async URL; normalize to asyncpg if postgres.
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+asyncpg://", 1)
        return url
    return "sqlite+aiosqlite:///./data/trips.db"


DATABASE_URL = _default_database_url()


class Base(DeclarativeBase):
    pass


class Trip(Base):
    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    query: Mapped[str] = mapped_column(Text)
    origin: Mapped[str | None] = mapped_column(Text, nullable=True)
    destination: Mapped[str | None] = mapped_column(Text, nullable=True)
    days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_date: Mapped[str | None] = mapped_column(Text, nullable=True)
    end_date: Mapped[str | None] = mapped_column(Text, nullable=True)

    itinerary: Mapped[str | None] = mapped_column(Text, nullable=True)
    places: Mapped[Any] = mapped_column(JSON, nullable=True)
    weather: Mapped[Any] = mapped_column(JSON, nullable=True)
    news: Mapped[Any] = mapped_column(JSON, nullable=True)
    logistics: Mapped[Any] = mapped_column(JSON, nullable=True)
    budget: Mapped[Any] = mapped_column(JSON, nullable=True)


def create_engine() -> AsyncEngine:
    return create_async_engine(DATABASE_URL, future=True)


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def init_db(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

