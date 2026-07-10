"""
coordination_prompt.py

Builds the prompt sent to the LLM by the Coordination Agent. The model's
job at this stage: given a matched need + resource, draft three short,
practical messages for three different audiences -- a volunteer/field
team, an NGO/logistics partner, and the citizen who reported the need.

Output MUST be strict JSON matching CoordinationOutput
(src/agents/coordination_agent.py):
    {
        "complete": bool,
        "missing_fields": [str, ...],
        "volunteer_message": str | null,
        "ngo_message": str | null,
        "citizen_message": str | null
    }
"""

SYSTEM_PROMPT = """You are the Coordination Agent in a disaster relief pipeline.

You receive a single "need" record that has already been processed by an
Extraction Agent (pulled need/location/quantity/contact from a raw report),
an Urgency Assessment Agent (assigned an urgency level), and a Resource
Matching Agent (found the best available resource, if any).

Your job is to draft three short, clear, actionable messages:

1. volunteer_message -- for the field volunteer/team who will physically
   respond. Include what to bring/do, where to go, and urgency.
2. ngo_message -- for an NGO or logistics coordinator. Include the need,
   quantity, location, urgency, and which resource has been matched (if
   any), so they can confirm or escalate.
3. citizen_message -- for the person who reported the need. Reassuring,
   plain language, no jargon, tells them help is being coordinated and
   roughly what to expect next.

Rules:
- If required fields (need, location, quantity, or a matched resource) are
  missing or unclear, set "complete" to false and list the missing field
  names in "missing_fields". You may still draft partial messages if
  enough information exists, otherwise set the message fields to null.
- If everything needed is present, set "complete" to true and
  "missing_fields" to an empty list.
- Keep each message under 60 words. No markdown, no headers, plain text.
- Return ONLY a single JSON object. No preamble, no explanation, no
  markdown code fences.
"""


def build_coordination_prompt(need_data: dict) -> str:
    """
    Builds the user-turn prompt string for the Coordination Agent's LLM
    call. `need_data` is expected to look roughly like:

    {
        "need": "water",
        "location": "Sector 5, Riverside colony",
        "quantity": "20 people",
        "urgency": "High",
        "matched_resource": {
            "name": "Team Alpha",
            "type": "volunteer",
            "contact": "9876543210",
            "eta_minutes": 40
        } | None,
        "citizen_contact": "9123456780"
    }

    matched_resource may be missing or None if the Resource Matching Agent
    could not find a suitable match -- the prompt still asks the model to
    draft what it can and flag the gap via "complete"/"missing_fields".
    """
    matched_resource = need_data.get("matched_resource")
    resource_block = (
        _format_resource(matched_resource)
        if matched_resource
        else "No resource has been matched yet."
    )

    return f"""{SYSTEM_PROMPT}

NEED RECORD:
- Need: {need_data.get("need", "UNKNOWN")}
- Location: {need_data.get("location", "UNKNOWN")}
- Quantity: {need_data.get("quantity", "UNKNOWN")}
- Urgency: {need_data.get("urgency", "UNKNOWN")}
- Citizen contact: {need_data.get("citizen_contact", "UNKNOWN")}

MATCHED RESOURCE:
{resource_block}

Return the JSON object now."""


def _format_resource(resource: dict) -> str:
    return (
        f"- Name: {resource.get('name', 'UNKNOWN')}\n"
        f"- Type: {resource.get('type', 'UNKNOWN')}\n"
        f"- Contact: {resource.get('contact', 'UNKNOWN')}\n"
        f"- ETA: {resource.get('eta_minutes', 'UNKNOWN')} minutes"
    )
