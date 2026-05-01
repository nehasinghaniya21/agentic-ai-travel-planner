from __future__ import annotations

import operator
from typing import Any, Annotated, TypedDict

class TravelState(TypedDict, total=False):
    # input
    user_input: str

    # parsed trip params
    origin: str
    destination: str
    days: int
    start_date: str  # ISO yyyy-mm-dd (optional)
    end_date: str    # ISO yyyy-mm-dd (optional)

    # routing / control
    next_action: str  # supervisor decision (node name)
    pending_questions: list[str]
    errors: list[str]
    step_count: int
    max_steps: int
    tools_executed: list[str]  # Track which tools have been called in strict order

    # node outputs
    places: Any
    flights: Any
    weather: Any
    # news: Any
    logistics: Any
    budget: Any

    itinerary: str

    # debug / observability (safe to merge across parallel branches)
    tool_events: Annotated[list[dict[str, Any]], operator.add]