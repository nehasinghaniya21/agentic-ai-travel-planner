from langgraph.graph import StateGraph, END
from state import TravelState
from agents import *
from memory import save_trip
import re
from datetime import date, datetime, timedelta

def _ensure_list(v):
    return v if isinstance(v, list) else []


def _coalesce_int(v, default: int) -> int:
    try:
        return int(v)
    except Exception:
        return default


def ask_user_node(state: TravelState):
    questions = state.get("pending_questions") or []
    if not questions:
        questions = ["Please provide the missing trip details (origin, destination, dates or number of days)."]
    msg = "I need a bit more info to plan this trip:\n\n" + "\n".join(f"- {q}" for q in questions)
    return {"itinerary": msg}


def supervisor_node(state: TravelState):
    """
    Router/supervisor: Enforce STRICT tool calling sequence.
    All tools MUST be called in order before compiling itinerary.
    No LLM decides whether to skip a tool.
    """
    step_count = _coalesce_int(state.get("step_count"), 0) + 1
    max_steps = _coalesce_int(state.get("max_steps"), 10)

    errors = _ensure_list(state.get("errors"))
    pending_questions: list[str] = []

    origin = state.get("origin")
    destination = state.get("destination")
    days = state.get("days")
    start_date = state.get("start_date")
    end_date = state.get("end_date")

    if not origin:
        pending_questions.append("What is the origin city?")
    if not destination:
        pending_questions.append("What is the destination city?")

    # require either days OR a date range
    if not days and not (start_date and end_date):
        pending_questions.append("How many days is the trip, or what are the start and end dates?")

    if pending_questions:
        return {
            "pending_questions": pending_questions,
            "next_action": "ask_user",
            "step_count": step_count,
            "max_steps": max_steps,
            "errors": errors,
        }

    if step_count > max_steps:
        errors.append(f"Reached max supervisor steps ({max_steps}).")
        return {
            "errors": errors,
            "next_action": "ask_user",
            "step_count": step_count,
            "max_steps": max_steps,
        }

    # STRICT MANDATORY SEQUENCE: All tools must be called in this order
    # Track which tools have been executed using a tools_executed list
    tools_executed = _ensure_list(state.get("tools_executed"))
    
    required_tools = ["search", "flights", "weather", "logistics", "budget"]
    
    # Find the next tool that hasn't been executed yet
    for tool in required_tools:
        if tool not in tools_executed:
            # This tool must be called now
            return {
                "next_action": tool,
                "step_count": step_count,
                "max_steps": max_steps,
                "errors": errors,
                "pending_questions": [],
            }
    
    # All required tools have been executed, now compile itinerary
    action = "compile_itinerary"

    return {
        "next_action": action,
        "step_count": step_count,
        "max_steps": max_steps,
        "errors": errors,
        "pending_questions": [],
    }


_MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def _to_iso(d: date) -> str:
    return d.isoformat()


def _parse_day_month(text: str, *, default_year: int) -> date | None:
    """
    Parse strings like '1st May', '8 May 2026', '01/05/2026' (d/m[/y]) into a date.
    """
    t = (text or "").strip()
    if not t:
        return None

    # numeric forms: 1/5/2026 or 01-05-2026 (assume day first)
    m_num = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b", t)
    if m_num:
        dd = int(m_num.group(1))
        mm = int(m_num.group(2))
        yy_raw = m_num.group(3)
        yy = default_year if not yy_raw else int(yy_raw) + (2000 if len(yy_raw) == 2 else 0)
        try:
            return date(yy, mm, dd)
        except ValueError:
            return None

    # word month forms: 1st May [2026]
    m_word = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})(?:\s+(\d{4}))?\b",
        t,
        re.IGNORECASE,
    )
    if not m_word:
        return None
    dd = int(m_word.group(1))
    month_name = (m_word.group(2) or "").lower()
    mm = _MONTHS.get(month_name)
    if not mm:
        return None
    yy = int(m_word.group(3)) if m_word.group(3) else default_year
    try:
        return date(yy, mm, dd)
    except ValueError:
        return None


def _parse_date_range(text: str) -> tuple[date | None, date | None]:
    """
    Parse ranges like:
    - 'between dates 1st May to 8th May'
    - 'from May 1 to May 8'
    - 'May 1 - May 8 2026'
    """
    t = (text or "").strip()
    if not t:
        return None, None

    default_year = datetime.now().year

    # Prefer explicit "between ... dates ..." segment if present to avoid matching
    # the earlier "origin X to destination Y" pattern.
    t2 = t
    m_between = re.search(r"\bbetween(?:\s+dates?)?\b(.+)$", t, re.IGNORECASE)
    if m_between:
        t2 = m_between.group(1)

    # Collect date-like substrings in order, then parse first two.
    date_spans: list[str] = []
    for m in re.finditer(r"\b\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}(?:\s+\d{4})?\b", t2, re.IGNORECASE):
        date_spans.append(m.group(0))
    for m in re.finditer(r"\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b", t2):
        date_spans.append(m.group(0))

    # keep original ordering by scanning left-to-right again using a combined regex
    ordered: list[str] = []
    for m in re.finditer(
        r"\b\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}(?:\s+\d{4})?\b|\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b",
        t2,
        re.IGNORECASE,
    ):
        ordered.append(m.group(0))

    if len(ordered) < 2:
        return None, None

    start = _parse_day_month(ordered[0], default_year=default_year)
    end = _parse_day_month(ordered[1], default_year=default_year)
    return start, end


def _parse_trip(user_input: str) -> dict:
    text = (user_input or "").strip()

    # days: "5-day", "5 day", "5 days"
    days = None
    m_days = re.search(r"\b(\d{1,2})\s*-\s*day\b|\b(\d{1,2})\s*days?\b", text, re.IGNORECASE)
    if m_days:
        days_str = next((g for g in m_days.groups() if g), None)
        if days_str:
            try:
                days = int(days_str)
            except ValueError:
                days = None

    origin = None
    destination = None

    # "from X to Y"
    m_from_to = re.search(r"\bfrom\s+(.+?)\s+to\s+(.+?)(?:[,.]|$)", text, re.IGNORECASE)
    if m_from_to:
        origin = m_from_to.group(1).strip()
        destination = m_from_to.group(2).strip()
    else:
        # "X to Y" (fallback)
        m_to = re.search(r"\b(.+?)\s+to\s+(.+?)(?:[,.]|$)", text, re.IGNORECASE)
        if m_to:
            origin = m_to.group(1).strip()
            destination = m_to.group(2).strip()

    start_dt, end_dt = _parse_date_range(text)
    if start_dt and end_dt and end_dt < start_dt:
        start_dt, end_dt = end_dt, start_dt

    # If dates were provided, they are the source of truth for trip length (inclusive).
    if start_dt and end_dt:
        days = (end_dt - start_dt).days + 1

    parsed: dict = {}
    if origin:
        parsed["origin"] = origin
    if destination:
        parsed["destination"] = destination
    if days is not None:
        parsed["days"] = days
    if start_dt:
        parsed["start_date"] = _to_iso(start_dt)
    if end_dt:
        parsed["end_date"] = _to_iso(end_dt)
    return parsed


def parse_trip_node(state: TravelState):
    return _parse_trip(state.get("user_input", ""))
    
def search_node(state):
    destination = state.get("destination")
    origin = state.get("origin")
    days = state.get("days")
    
    # Build structured context for search agent
    context = f"""Trip Details:
        - Origin: {origin}
        - Destination: {destination}
        - Days: {days}

        Task: Search for attractions, activities, and places of interest in {destination}. Use a natural-language query about "things to do in {destination}" or "attractions in {destination}" when calling search_places tool."""
            
    result, events = run_search_agent(context)
    tools_executed = _ensure_list(state.get("tools_executed"))
    if "search" not in tools_executed:
        tools_executed.append("search")
    return {"places": result, "tool_events": events, "tools_executed": tools_executed}


def flights_node(state):
    origin = state.get("origin")
    destination = state.get("destination")
    days = state.get("days")
    start_date = state.get("start_date")
    end_date = state.get("end_date")
    
    # Build structured context for flights agent
    context = f"""Trip Details:
        - Origin: {origin}
        - Destination: {destination}
        - Days: {days}
        - Start Date: {start_date}
        - End Date: {end_date}

        Task: Search for flights from {origin} to {destination}. Use the route format: "{origin},{destination}" when calling search_flights tool."""
            
    result, events = run_flights_agent(context)
    tools_executed = _ensure_list(state.get("tools_executed"))
    if "flights" not in tools_executed:
        tools_executed.append("flights")
    return {"flights": result, "tool_events": events, "tools_executed": tools_executed}


def weather_node(state):
    destination = state.get("destination")
    origin = state.get("origin")
    days = state.get("days")
    start_date = state.get("start_date")
    end_date = state.get("end_date")
    
    # Build structured context for weather agent
    context = f"""Trip Details:
    - Origin: {origin}
    - Destination: {destination}
    - Days: {days}
    - Start Date: {start_date}
    - End Date: {end_date}

    Task: Get weather forecast for the destination: {destination}. Use the city name "{destination}" when calling get_weather tool."""
        
    result, events = run_weather_agent(context)
    tools_executed = _ensure_list(state.get("tools_executed"))
    if "weather" not in tools_executed:
        tools_executed.append("weather")
    return {"weather": result, "tool_events": events, "tools_executed": tools_executed}


def news_node(state):
    destination = state.get("destination")
    origin = state.get("origin")
    days = state.get("days")
    
    # Build structured context for news agent
    context = f"""Trip Details:
        - Origin: {origin}
        - Destination: {destination}
        - Days: {days}

        Task: Get travel news and advisories for the destination: {destination}. Use the location name "{destination}" when calling get_travel_news tool."""
            
    result, events = run_news_agent(context)
    tools_executed = _ensure_list(state.get("tools_executed"))
    if "news" not in tools_executed:
        tools_executed.append("news")
    return {"news": result, "tool_events": events, "tools_executed": tools_executed}


def logistics_node(state):
    origin = state.get("origin")
    destination = state.get("destination")
    days = state.get("days")
    start_date = state.get("start_date")
    end_date = state.get("end_date")
    
    # Build structured context for logistics agent
    context = f"""Trip Details:
        - Origin: {origin}
        - Destination: {destination}
        - Days: {days}
        - Start Date: {start_date}
        - End Date: {end_date}

        Task: Estimate distance and logistics between {origin} and {destination}. Use the route format: "{origin},{destination}" when calling get_distance tool."""
            
    result, events = run_logistics_agent(context)
    # Provide a stable, non-hallucinatory payload to the itinerary generator.
    route_str = f"{origin} -> {destination}" if origin and destination else "(missing origin/destination)"
    logistics_text = f"Route: {route_str}\nDistance tool output: {result}"
    tools_executed = _ensure_list(state.get("tools_executed"))
    if "logistics" not in tools_executed:
        tools_executed.append("logistics")
    return {"logistics": logistics_text, "tool_events": events, "tools_executed": tools_executed}


def budget_node(state):
    destination = state.get("destination")
    origin = state.get("origin")
    days = state.get("days")
    start_date = state.get("start_date")
    end_date = state.get("end_date")
    
    # Build structured context for budget agent
    context = f"""Trip Details:
        - Origin: {origin}
        - Destination: {destination}
        - Days: {days}
        - Start Date: {start_date}
        - End Date: {end_date}

        Task: Estimate budget for a trip to {destination}. Use the destination name "{destination}" when calling estimate_budget tool."""
            
    result, events = run_budget_agent(context)
    tools_executed = _ensure_list(state.get("tools_executed"))
    if "budget" not in tools_executed:
        tools_executed.append("budget")
    return {"budget": result, "tool_events": events, "tools_executed": tools_executed}


def compile_itinerary_node(state):
    day_date_lines = ""
    try:
        start_iso = state.get("start_date")
        end_iso = state.get("end_date")
        n_days = state.get("days")
        if start_iso and end_iso and isinstance(n_days, int) and n_days > 0:
            start_d = date.fromisoformat(start_iso)
            end_d = date.fromisoformat(end_iso)
            # Build an explicit mapping the model must follow.
            # If n_days disagrees with the range, prefer the range length.
            range_days = (end_d - start_d).days + 1
            total = range_days if range_days > 0 else n_days
            lines = []
            for i in range(total):
                lines.append(f"Day {i+1}: {(start_d + timedelta(days=i)).isoformat()}")
            day_date_lines = "\n".join(lines)
    except Exception:
        day_date_lines = ""

    trip_constraints = f"""Trip constraints (MUST follow exactly):
        Origin: {state.get('origin')}
        Destination: {state.get('destination')}
        Trip length (days): {state.get('days')}
        Start date (ISO): {state.get('start_date')}
        End date (ISO): {state.get('end_date')}
        Day/date mapping (use these exact dates; do NOT change year):
        {day_date_lines or '(no date mapping available)'}
        Rules:
        - Produce EXACTLY {state.get('days')} days in the day-by-day plan (no more, no less).
        - If start/end dates are provided, label each day with its date using the Day/date mapping above.
        - Do NOT invent or change the year. Only use the year shown in the ISO dates above.
        - Do NOT output any standalone preamble line before the 'Day-by-day plan' heading.
        """

    combined = f"""Trip context (use ALL sections below EXACTLY as provided; do not ignore, skip, or invent any section):

        {trip_constraints}

        ===== REQUIRED: All the following tools have been executed and their data MUST be included =====

        Section 1 - PLACES (from search_places tool):
        {state.get('places')}

        Section 2 - FLIGHTS (from search_flights tool):
        {state.get('flights')}

        Section 3 - WEATHER (from get_weather tool):
        {state.get('weather')}

        Section 4 - LOGISTICS / DISTANCE (from get_distance tool):
        {state.get('logistics')}

        Section 5 - BUDGET (from estimate_budget tool):
        {state.get('budget')}

        ===== END TOOL OUTPUTS =====
        """

    compiler_prompt = (
        "Generate a detailed day-to-day itinerary. "
        "CRITICAL: You MUST include and reference ALL of the following sections in order:\n"
        "1) Travel logistics section (must reference flight options, times, airlines, prices from SECTION 2)\n"
        "2) Day-by-day plan (must integrate activities from SECTION 1 - places, respecting dates from constraints)\n"
        "3) Weather-aware packing note (must reference SECTION 3 - weather data)\n"
        "4) Weather forecast by day (must show SECTION 3 data for each day with highs/lows)\n"
        "5) Distance & route summary (must include SECTION 4 - logistics data)\n"
        "6) Budget breakdown (must show SECTION 5 - budget details)\n\n"
        "MANDATORY RULES:\n"
        "- DO NOT skip, omit, or ignore any of the 5 tool-generated sections above.\n"
        "- Reference each section explicitly by name in your itinerary.\n"
        "- If a section contains data, integrate it into the appropriate part of the itinerary.\n"
        "- Do NOT make up or invent information not present in the provided sections.\n"
        "- Your output MUST clearly show that ALL tools were used to create this itinerary."
    )
    result, events = run_compiler_agent(f"{compiler_prompt}\n\n{combined}")

    return {"itinerary": result, "tool_events": events}

# 💾 Memory
def memory_node(state):
    save_trip({
        "query": state["user_input"],
        "itinerary": state["itinerary"],
        "places": state.get("places"),
        "flights": state.get("flights"),
        "weather": state.get("weather"),
        # "news": state.get("news"),
        "logistics": state.get("logistics"),
        "budget": state.get("budget"),
    })
    return {}


def build_graph():
    builder = StateGraph(TravelState)

    # Nodes
    builder.add_node("parse_trip", parse_trip_node)
    builder.add_node("supervisor", supervisor_node)
    builder.add_node("ask_user", ask_user_node)
    builder.add_node("search", search_node)
    builder.add_node("flights", flights_node)
    builder.add_node("weather", weather_node)
    # builder.add_node("news", news_node)
    builder.add_node("logistics", logistics_node)
    builder.add_node("budget", budget_node)
    builder.add_node("compile_itinerary", compile_itinerary_node)
    builder.add_node("memory", memory_node)

    # Entry
    builder.set_entry_point("parse_trip")
    builder.add_edge("parse_trip", "supervisor")

    def _route(state: TravelState) -> str:
        return state.get("next_action") or "ask_user"

    builder.add_conditional_edges(
        "supervisor",
        _route,
        {
            "ask_user": "ask_user",
            "search": "search",
            "flights": "flights",
            "weather": "weather",
            # "news": "news",
            "logistics": "logistics",
            "budget": "budget",
            "compile_itinerary": "compile_itinerary",
        },
    )

    # Loop back after each specialist step
    builder.add_edge("search", "supervisor")
    builder.add_edge("flights", "supervisor")
    builder.add_edge("weather", "supervisor")
    # builder.add_edge("news", "supervisor")
    builder.add_edge("logistics", "supervisor")
    builder.add_edge("budget", "supervisor")

    # Terminal paths
    builder.add_edge("ask_user", END)
    builder.add_edge("compile_itinerary", "memory")
    builder.add_edge("memory", END)

    return builder.compile()


async def ainvoke_graph(state: TravelState) -> TravelState:
    """
    Async entrypoint for FastAPI: uses LangGraph async execution.
    """
    g = build_graph()
    return await g.ainvoke(state)