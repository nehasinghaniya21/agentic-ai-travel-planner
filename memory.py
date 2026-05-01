"""
Backward-compatible memory facade.

In production, use Postgres via SQLAlchemy async in `db.py` / `storage.py`.
If the DB is not configured, we fall back to a simple local JSON file.
"""

from __future__ import annotations

import json
import os
from typing import Any

MEMORY_FILE = "data/trips.json"


def _json_load() -> list[dict[str, Any]]:
    if not os.path.exists(MEMORY_FILE):
        return []
    try:
        with open(MEMORY_FILE, "r") as f:
            content = f.read().strip()
            if not content:
                return []
            data = json.loads(content)
            return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def _json_save(trip_data: dict[str, Any]) -> None:
    data = _json_load()
    data.append(trip_data)
    os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
    with open(MEMORY_FILE, "w") as f:
        json.dump(data, f, indent=2)


def load_memory() -> list[dict[str, Any]]:
    # Streamlit sidebar uses this; keep it sync and local-safe.
    return _json_load()


def save_trip(trip_data: dict[str, Any]) -> None:
    # For local runs without the API/DB, persist to JSON.
    _json_save(trip_data)