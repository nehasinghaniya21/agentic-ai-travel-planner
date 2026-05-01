from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from db import create_engine, create_sessionmaker, init_db
from graph import build_graph, ainvoke_graph
from storage import save_trip_db, load_trips_db


app = FastAPI(title="AI Travel Planner API")

engine = create_engine()
SessionLocal = create_sessionmaker(engine)
graph = build_graph()


@app.on_event("startup")
async def _startup() -> None:
    await init_db(engine)


class PlanRequest(BaseModel):
    user_input: str
    origin: str | None = None
    destination: str | None = None
    days: int | None = None
    start_date: str | None = None
    end_date: str | None = None
    budget: str | None = None

    max_steps: int = 10


class PlanResponse(BaseModel):
    result: dict[str, Any]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/plan", response_model=PlanResponse)
async def plan(req: PlanRequest) -> PlanResponse:
    # Invoke graph (sync invoke is OK here; tool calls are still sync today).
    # We'll upgrade to async graph/tools next.
    init_state = {
        "user_input": req.user_input,
        "origin": req.origin,
        "destination": req.destination,
        "days": req.days,
        "start_date": req.start_date,
        "end_date": req.end_date,
        "places": None,
        "flights": None,
        "weather": None,
        # "news": None,
        "logistics": None,
        "budget": None,
        "itinerary": None,
        "tool_events": [],
        "pending_questions": [],
        "next_action": None,
        "errors": [],
        "step_count": 0,
        "max_steps": 20,  # Increased for stricter agent flow with tracking
        "tools_executed": [],  # Track executed tools for strict ordering
    }

    # Prefer async graph execution inside FastAPI.
    result = await ainvoke_graph(init_state)

    # Save to DB (best-effort). If DB is misconfigured, API should still return result.
    try:
        async with SessionLocal() as session:
            await save_trip_db(
                session,
                {
                    "query": result.get("user_input", req.user_input),
                    "origin": result.get("origin"),
                    "destination": result.get("destination"),
                    "days": result.get("days"),
                    "start_date": result.get("start_date"),
                    "end_date": result.get("end_date"),
                    "itinerary": result.get("itinerary"),
                    "places": result.get("places"),
                    "flights": result.get("flights"),
                    "weather": result.get("weather"),
                    # "news": result.get("news"),
                    "logistics": result.get("logistics"),
                    "budget": result.get("budget"),
                },
            )
    except Exception:
        pass

    return PlanResponse(result=result)


@app.get("/trips")
async def trips(limit: int = 50) -> dict[str, Any]:
    async with SessionLocal() as session:
        items = await load_trips_db(session, limit=limit)
    return {"items": items}

