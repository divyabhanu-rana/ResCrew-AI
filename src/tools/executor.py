"""
Executes "action" tool calls that agents can invoke mid-conversation.
This is the bridge between an LLM's tool_use request and real Python /
database logic — the actual function-calling layer of the system.
"""
from typing import Any, Dict

from src.database.sqlite_db import DisasterDB
from src.utils.constants import KNOWN_LOCATIONS


def geocode_location(location_name: str) -> Dict[str, Any]:
    key = (location_name or "").strip().lower()
    for name, coords in KNOWN_LOCATIONS.items():
        if name in key:
            return {"location": name, "lat": coords[0], "lon": coords[1], "found": True}
    return {"location": location_name, "lat": 0.0, "lon": 0.0, "found": False}


def get_available_resources(resource_type: str, db: DisasterDB) -> Dict[str, Any]:
    resources = db.get_resources(status="available", resource_type=resource_type)
    return {"count": len(resources), "resources": [r.model_dump() for r in resources]}


def execute_tool(name: str, tool_input: Dict[str, Any], db: DisasterDB) -> Dict[str, Any]:
    """Dispatch a tool_use block by name to the matching Python function."""
    if name == "geocode_location":
        return geocode_location(tool_input.get("location_name", ""))
    if name == "get_available_resources":
        return get_available_resources(tool_input.get("resource_type", ""), db)
    return {"error": f"Unknown tool: {name}"}
