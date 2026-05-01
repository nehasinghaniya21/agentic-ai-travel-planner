from langchain.tools import tool
from config import *
import httpx
import asyncio

# 🔍 Search Tool
@tool
def search_places(query: str):
    """Search for top travel places."""
    return _async_run(search_places_async(query))


async def search_places_async(query: str):
    url = "https://api.tavily.com/search"
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.post(
            url,
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
            },
        )
        res.raise_for_status()
        return res.json()

# 🌦 Weather Tool
@tool
def get_weather(city: str):
    """Get weather forecast."""
    return _async_run(get_weather_async(city))


async def get_weather_async(city: str):
    url = "http://api.openweathermap.org/data/2.5/weather"
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.get(
            url,
            params={"q": city, "appid": OPENWEATHER_API_KEY},
        )
        res.raise_for_status()
        return res.json()

# 📰 Safety / News Tool
@tool
def get_travel_news(location: str):
    """Get latest travel safety news."""
    return _async_run(get_travel_news_async(location))


async def get_travel_news_async(location: str):
    url = "https://newsapi.org/v2/everything"
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.get(url, params={"q": location, "apiKey": NEWS_API_KEY})
        res.raise_for_status()
        return res.json()


def _async_run(coro):
    """
    Run a coroutine from sync code, even if there's already an event loop (e.g., FastAPI/Streamlit).
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # Create a dedicated loop in a thread-safe way.
        # httpx.AsyncClient is async-safe; run in new loop to avoid 'asyncio.run' error.
        new_loop = asyncio.new_event_loop()
        try:
            return new_loop.run_until_complete(coro)
        finally:
            new_loop.close()
    return asyncio.run(coro)

# 📍 Distance Tool
@tool
def get_distance(route: str):
    """Estimate distance between two places.

    Expects a single string like: "origin,destination" or "origin | destination".
    """
    text = (route or "").strip()
    origin = destination = None

    if "," in text:
        parts = [p.strip() for p in text.split(",", 1)]
        if len(parts) == 2:
            origin, destination = parts
    elif "|" in text:
        parts = [p.strip() for p in text.split("|", 1)]
        if len(parts) == 2:
            origin, destination = parts

    if not origin or not destination:
        return "Please provide route as 'origin,destination' (e.g., 'Chicago,San Francisco')."

    return f"Estimated distance between {origin} and {destination} is ~10-50 km (mock)."

# ✈️ Flight Search Tool
@tool
def search_flights(route: str):
    """Search for flight options between two cities.
    
    Expects a single string like: "origin,destination" or "origin to destination".
    Returns flight options with airlines, prices, and departure times.
    """
    return _async_run(search_flights_async(route))


async def search_flights_async(route: str):
    """
    Search for flights using Tavily API with flight-specific queries.
    Returns formatted flight information.
    """
    text = (route or "").strip()
    origin = destination = None

    if "," in text:
        parts = [p.strip() for p in text.split(",", 1)]
        if len(parts) == 2:
            origin, destination = parts
    elif " to " in text.lower():
        parts = [p.strip() for p in text.split(" to ", 1)]
        if len(parts) == 2:
            origin, destination = parts

    if not origin or not destination:
        return "Please provide route as 'origin,destination' or 'origin to destination' (e.g., 'New York to London')."

    # Search for flight information
    query = f"flights from {origin} to {destination} prices airlines schedule 2026"
    
    url = "https://api.tavily.com/search"
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            res = await client.post(
                url,
                json={
                    "api_key": TAVILY_API_KEY,
                    "query": query,
                    "include_answer": True,
                    "max_results": 5,
                },
            )
            res.raise_for_status()
            data = res.json()
            
            # Format the flight results
            results = data.get("results", [])
            formatted_results = f"Flights from {origin} to {destination}:\n\n"
            
            if results:
                for i, result in enumerate(results[:5], 1):
                    title = result.get("title", "Flight Info")
                    content = result.get("content", "")
                    url_val = result.get("url", "")
                    formatted_results += f"{i}. {title}\n"
                    if content:
                        formatted_results += f"   Details: {content[:200]}...\n"
                    if url_val:
                        formatted_results += f"   Link: {url_val}\n"
                    formatted_results += "\n"
            else:
                formatted_results += "No specific flight information found. Recommend checking airline websites directly.\n"
            
            return formatted_results
    except Exception as e:
        return f"Error searching flights: {str(e)}\nRecommend checking Skyscanner, Google Flights, or airline websites for {origin} to {destination}."

# 💰 Budget Tool
@tool
def estimate_budget(destination: str):
    """Estimate trip cost."""
    return f"Estimated budget for {destination}: $800-$1500 (mock)."