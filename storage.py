from __future__ import annotations

from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from db import Trip


async def save_trip_db(session: AsyncSession, trip_data: dict[str, Any]) -> int:
    trip = Trip(
        query=trip_data.get("query", ""),
        origin=trip_data.get("origin"),
        destination=trip_data.get("destination"),
        days=trip_data.get("days"),
        start_date=trip_data.get("start_date"),
        end_date=trip_data.get("end_date"),
        itinerary=trip_data.get("itinerary"),
        places=trip_data.get("places"),
        weather=trip_data.get("weather"),
        # news=trip_data.get("news"),
        logistics=trip_data.get("logistics"),
        budget=trip_data.get("budget"),
    )
    session.add(trip)
    await session.commit()
    await session.refresh(trip)
    return trip.id


async def load_trips_db(session: AsyncSession, limit: int = 50) -> list[dict[str, Any]]:
    stmt = select(Trip).order_by(desc(Trip.created_at)).limit(limit)
    res = await session.execute(stmt)
    trips: list[Trip] = list(res.scalars().all())
    out: list[dict[str, Any]] = []
    for t in trips:
        out.append(
            {
                "id": t.id,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "query": t.query,
                "origin": t.origin,
                "destination": t.destination,
                "days": t.days,
                "start_date": t.start_date,
                "end_date": t.end_date,
                "itinerary": t.itinerary,
                "places": t.places,
                "weather": t.weather,
                # "news": t.news,
                "logistics": t.logistics,
                "budget": t.budget,
            }
        )
    return out

