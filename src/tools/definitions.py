"""
OpenAI-compatible tool ("function calling") schemas shared by every agent.

Two categories of tools live here:
  - "recorder" tools: force the model to emit structured data instead of
    free text (used by extraction / reflection / matching / coordination
    agents to get reliable, schema-shaped output).
  - "action" tools: let the model actively query the world (resource DB,
    geocoding) mid-conversation before producing its final answer. This is
    the real agentic function-calling loop, not just structured output.
"""

RECORD_EXTRACTED_NEED = {
    "name": "record_extracted_need",
    "description": "Record the structured disaster need extracted from a raw report.",
    "input_schema": {
        "type": "object",
        "properties": {
            "need_type": {
                "type": "string",
                "enum": ["water", "food", "shelter", "medical", "clothing",
                         "rescue", "power", "sanitation", "transport", "other"],
            },
            "quantity": {"type": "integer", "minimum": 1},
            "location": {"type": "string"},
            "urgency": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
            "summary": {"type": "string"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        },
        "required": ["need_type", "quantity", "location", "urgency", "summary", "confidence"],
    },
}

FLAG_ISSUE = {
    "name": "flag_review_issue",
    "description": "Record the result of reviewing a previously extracted need for accuracy.",
    "input_schema": {
        "type": "object",
        "properties": {
            "is_valid": {"type": "boolean"},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "issues": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["is_valid", "confidence", "issues"],
    },
}

SELECT_BEST_MATCH = {
    "name": "select_best_match",
    "description": "Choose the best resource candidate for a need and explain why.",
    "input_schema": {
        "type": "object",
        "properties": {
            "resource_id": {"type": "string"},
            "rationale": {"type": "string"},
        },
        "required": ["resource_id", "rationale"],
    },
}

CREATE_DISPATCH_PLAN = {
    "name": "create_dispatch_plan",
    "description": "Produce a concrete coordination / dispatch plan for field teams.",
    "input_schema": {
        "type": "object",
        "properties": {
            "action_summary": {"type": "string"},
            "dispatch_instructions": {"type": "string"},
            "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
            "contacts_to_notify": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["action_summary", "dispatch_instructions", "priority", "contacts_to_notify"],
    },
}

# --- Action tools: real function calls the agent can invoke -------------

GET_AVAILABLE_RESOURCES = {
    "name": "get_available_resources",
    "description": "Query the live resource database for available resources of a given type.",
    "input_schema": {
        "type": "object",
        "properties": {
            "resource_type": {"type": "string"},
        },
        "required": ["resource_type"],
    },
}

GEOCODE_LOCATION = {
    "name": "geocode_location",
    "description": "Resolve a free-text location name to approximate latitude/longitude using the known-locations gazetteer.",
    "input_schema": {
        "type": "object",
        "properties": {"location_name": {"type": "string"}},
        "required": ["location_name"],
    },
}
