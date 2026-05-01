import re
import time
from langchain_groq import ChatGroq
from tools import *
import os

# 🔑 Groq API Key
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# ⚡ Groq LLM
llm = ChatGroq(
    api_key=GROQ_API_KEY,
    model="llama-3.1-8b-instant"   # or "llama-3.1-8b-instant"
)

# 🧰 Tools registry
TOOLS = {
    "search_places": search_places,
    "search_flights": search_flights,
    "get_weather": get_weather,
    # "get_travel_news": get_travel_news,
    "get_distance": get_distance,
    "estimate_budget": estimate_budget,
}


def extract_tool(response_text: str):
    """Safer parsing of tool calls"""
    action_match = re.search(r"Action:\s*(.*)", response_text)
    input_match = re.search(r"Action Input:\s*(.*)", response_text)

    tool_name = action_match.group(1).strip() if action_match else None
    tool_input = input_match.group(1).strip() if input_match else ""

    return tool_name, tool_input


def _extract_thought(response_text: str) -> str | None:
    thought_match = re.search(r"Thought:\s*(.*)", response_text)
    return thought_match.group(1).strip() if thought_match else None


# Tool descriptions for the prompt — gives the LLM richer context so it
# understands what each tool does and what format the input should be.
TOOL_DESCRIPTIONS = {
    "search_places": "search_places(query: str) — Search for top travel attractions and places of interest. Input: a natural-language query, e.g. 'things to do in Paris'.",
    "search_flights": "search_flights(route: str) — Search for available flights, airlines, prices, and schedules. Input: 'origin,destination' or 'origin to destination', e.g. 'New York,London'.",
    "get_weather": "get_weather(city: str) — Get the current weather forecast for a city. Input: city name, e.g. 'Tokyo'.",
    # "get_travel_news": "get_travel_news(location: str) — Get the latest travel safety advisories and news for a location. Input: location name, e.g. 'Bangkok'.",
    "get_distance": "get_distance(route: str) — Estimate the distance between two places. Input: 'origin,destination', e.g. 'Chicago,San Francisco'.",
    "estimate_budget": "estimate_budget(destination: str) — Estimate the total trip cost for a destination. Input: destination name, e.g. 'Rome'.",
}


def run_agent(
    user_input: str,
    system_prompt: str,
    *,
    node_name: str = "agent",
    allowed_tools: list[str] | None = None,
    require_tool_call: bool = False,
):
    """
    ReAct-style agent loop using Groq LLM.

    Args:
        user_input: The user query or structured input for this agent.
        system_prompt: The role/instruction prompt for this agent.
        node_name: Label used in event records for observability.
        allowed_tools: Whitelist of tool names this agent may use.
        require_tool_call: When True, the agent MUST call a tool at least once
            before a Final Answer is accepted. This prevents the LLM from
            hallucinating an answer without actually invoking the tool.
    """

    tool_registry = TOOLS
    if allowed_tools is not None:
        tool_registry = {name: TOOLS[name] for name in allowed_tools if name in TOOLS}

    # If no tools are allowed for this node, don't use the ReAct tool format at all.
    # It can cause the model to emit tool calls anyway and never return usable text.
    if allowed_tools is not None and len(tool_registry) == 0:
        started = time.time()
        prompt = f"""
            {system_prompt}

            Return a complete response as plain text.

            User Input: {user_input}
            """
        response = llm.invoke(prompt).content
        elapsed_ms = int((time.time() - started) * 1000)
        events: list[dict] = [
            {"type": "final", "node": node_name, "text": response, "elapsed_ms": elapsed_ms}
        ]
        return (response or "").strip(), events

    # Build a rich tool description block so the LLM understands each tool.
    tool_desc_lines = "\n".join(
        f"  - {TOOL_DESCRIPTIONS.get(name, name)}"
        for name in tool_registry
    )

    prompt = f"""
        {system_prompt}

        You are an agent that MUST use the available tools to answer the question.
        Do NOT answer from memory or make up information — always call a tool first.
        Available tools:
        {tool_desc_lines}

        You MUST follow this EXACT format on FIRST response (do not add extra lines):

        Thought: <reason>
        Action: <one of: {', '.join(tool_registry.keys())}>
        Action Input: <input>

        After receiving Observation, you will provide Final Answer.

        CRITICAL:
        - Emit Thought, Action, and Action Input on separate lines
        - Do NOT skip the tool call
        - Call a tool IMMEDIATELY in first response

        User Input: {user_input}
        """

    events: list[dict] = []
    tool_called = False  # track whether at least one tool has been invoked

    for iteration in range(3):  # max steps (reduced to prevent timeouts)
        started = time.time()
        response = llm.invoke(prompt).content
        elapsed_ms = int((time.time() - started) * 1000)

        thought = _extract_thought(response)
        if thought:
            events.append(
                {
                    "type": "thought",
                    "node": node_name,
                    "text": thought,
                    "elapsed_ms": elapsed_ms,
                }
            )

        # ✅ FINAL ANSWER — only accept if tool was already called (when required)
        if "Final Answer:" in response:
            if require_tool_call and not tool_called:
                # LLM tried to skip the tool — inject a correction and retry.
                prompt += (
                    f"\nObservation: CRITICAL ERROR - You did not call a tool. You MUST call {list(tool_registry.keys())[0]} now.\n"
                    f"Format: Thought: [reason]\n"
                    f"Action: {list(tool_registry.keys())[0]}\n"
                    f"Action Input: [input]\n"
                )
                events.append(
                    {
                        "type": "thought",
                        "node": node_name,
                        "text": "[Enforcing tool call]",
                        "elapsed_ms": elapsed_ms,
                    }
                )
                continue  # retry the loop

            final = response.split("Final Answer:")[-1].strip()
            events.append(
                {
                    "type": "final",
                    "node": node_name,
                    "text": final,
                    "elapsed_ms": elapsed_ms,
                }
            )
            return final, events

        # 🧠 TOOL CALL
        if "Action:" in response:
            tool_name, tool_input = extract_tool(response)

            tool = tool_registry.get(tool_name)

            if tool:
                try:
                    tool_started = time.time()
                    result = tool.invoke(tool_input)
                    tool_elapsed_ms = int((time.time() - tool_started) * 1000)
                    tool_called = True
                except Exception as e:
                    result = f"Tool error: {str(e)}"
                    tool_elapsed_ms = None
            else:
                result = f"Invalid tool: {tool_name}. Available tools: {list(tool_registry.keys())}"
                tool_elapsed_ms = None

            events.append(
                {
                    "type": "tool",
                    "node": node_name,
                    "tool_name": tool_name,
                    "tool_input": tool_input,
                    "observation": result,
                    "llm_elapsed_ms": elapsed_ms,
                    "tool_elapsed_ms": tool_elapsed_ms,
                }
            )

            # feed observation back into LLM
            prompt += f"\nObservation: {result}\n"
        else:
            # LLM didn't emit proper format — push it to do so
            if not tool_called and iteration < 2:
                tool_name = list(tool_registry.keys())[0]
                prompt += (
                    f"\nObservation: FORMAT ERROR. You must emit Action and Action Input. Retry:\n"
                    f"Action: {tool_name}\n"
                    f"Action Input: [the input]\n"
                )

    msg = "Could not complete request after max iterations."
    events.append({"type": "error", "node": node_name, "text": msg})
    return msg, events


def _format_tavily_results(result) -> str:
    """
    Convert Tavily JSON into a stable short summary for downstream prompts.
    """
    if not isinstance(result, dict):
        return str(result)

    items = result.get("results")
    if not isinstance(items, list) or not items:
        return str(result)

    lines: list[str] = []
    for r in items[:7]:
        if not isinstance(r, dict):
            continue
        title = (r.get("title") or "").strip()
        url = (r.get("url") or "").strip()
        snippet = (r.get("content") or r.get("snippet") or "").strip()
        line = "- "
        if title:
            line += title
        if url:
            line += f" ({url})"
        if snippet:
            line += f": {snippet}"
        if line != "- ":
            lines.append(line)

    return "\n".join(lines) if lines else str(result)


def run_search_agent(query: str):
    """
    Places/attractions discovery agent (tool: search_places).
    Returns a normalized text summary and tool events.
    """
    final, events = run_agent(
        query,
        """You are a travel attractions specialist. Your job is to search for interesting places, attractions, and activities.
IMPORTANT: You MUST use the search_places tool with a natural-language query about things to do and attractions.
You will receive trip details and must extract the destination, then search for attractions there.
Do not make up information — always call search_places and use its results.""",
        node_name="search",
        allowed_tools=["search_places"],
        require_tool_call=True,
    )
    # The ReAct loop returns final text; but if the tool result was returned directly, it may be JSON-like.
    # Downstream compiler works best with a consistent, concise summary.
    return final, events


def run_flights_agent(route: str):
    """
    Flight search agent (tool: search_flights).
    Returns flight information and travel options.
    """
    return run_agent(
        route,
        """You are a flight booking specialist. Your job is to search for available flights between two cities.
IMPORTANT: You MUST use the search_flights tool. You will receive trip details including origin and destination cities.
Extract the origin and destination from the trip details provided.
Call search_flights with the format: "origin,destination" (e.g., "New York,London").
Do not make up flight information — always call search_flights and use its results.""",
        node_name="flights",
        allowed_tools=["search_flights"],
        require_tool_call=True,
    )


def run_weather_agent(destination_or_query: str):
    """
    Weather specialist agent (tool: get_weather).
    Returns weather forecast for the destination.
    """
    return run_agent(
        destination_or_query,
        """You are a weather specialist for travel. Your job is to get the weather forecast for the trip destination.
IMPORTANT: You MUST use the get_weather tool. You will receive trip details including the destination city.
Extract the destination city name from the trip details.
Call get_weather with just the city name (e.g., "Tokyo" or "Paris").
Do not make up weather information — always call get_weather and use its results.""",
        node_name="weather",
        allowed_tools=["get_weather"],
        require_tool_call=True,
    )


def run_news_agent(destination_or_query: str):
    """
    Travel news and advisories specialist (tool: get_travel_news).
    Returns travel advisories and relevant news.
    """
    return run_agent(
        destination_or_query,
        """You are a travel safety advisor. Your job is to find the latest travel advisories and news for the destination.
IMPORTANT: You MUST use the get_travel_news tool. You will receive trip details including the destination.
Extract the destination from the trip details.
Call get_travel_news with the destination location name.
Do not make up information — always call get_travel_news and use its results.""",
        node_name="news",
        allowed_tools=["get_travel_news"],
        require_tool_call=True,
    )


def run_logistics_agent(route: str):
    """
    Logistics and distance specialist (tool: get_distance).
    Returns distance and logistics information between two places.
    """
    return run_agent(
        route,
        """You are a travel logistics specialist. Your job is to estimate distance and logistics between two cities.
IMPORTANT: You MUST use the get_distance tool. You will receive trip details including origin and destination.
Extract the origin and destination cities from the trip details.
Call get_distance with the format: "origin,destination" (e.g., "Chicago,San Francisco").
Do not make up information — always call get_distance and use its results.""",
        node_name="logistics",
        allowed_tools=["get_distance"],
        require_tool_call=True,
    )


def run_budget_agent(destination_or_query: str):
    """
    Budget estimation specialist (tool: estimate_budget).
    Returns realistic budget range and cost breakdown.
    """
    return run_agent(
        destination_or_query,
        """You are a travel budget advisor. Your job is to estimate the cost of a trip to a destination.
IMPORTANT: You MUST use the estimate_budget tool. You will receive trip details including the destination.
Extract the destination city name from the trip details.
Call estimate_budget with just the destination name (e.g., "Rome" or "Bangkok").
Do not make up budget information — always call estimate_budget and use its results.""",
        node_name="budget",
        allowed_tools=["estimate_budget"],
        require_tool_call=True,
    )


def run_compiler_agent(context: str):
    # No tools for compiler
    return run_agent(
        context,
        "Compile a final itinerary response using the provided context and constraints.",
        node_name="compile_itinerary",
        allowed_tools=[],
    )