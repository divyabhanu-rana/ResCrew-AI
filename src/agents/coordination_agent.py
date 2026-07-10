"""
coordination_agent.py

Coordination Agent: takes matched need data (post Extraction -> Urgency ->
Resource Matching) and drafts three messages -- volunteer, NGO, citizen --
for the Reflection Agent to review before human approval and dispatch.

NOTE FOR THE TEAM: uses a Pydantic schema (CoordinationOutput) so the
output is validated automatically -- same pattern as the Structured-Output
Workflow assignment (recipe-to-JSON with Gemini + Pydantic). Swap
`call_llm()` for whichever LLM client the project already uses in
extraction_agent.py / reflection_agent.py, so all agents talk to the model
the same way.

Changes from the earlier draft:
- call_llm() now gets retried a couple of times before giving up.
- If the LLM is unreachable or keeps returning bad JSON, we fall back to
  templated messages instead of crashing the whole pipeline.
- complete=False (missing fields) is now handled explicitly -- we still
  return a valid CoordinationOutput with a human-readable note, so the
  Reflection Agent always has something to check "Needs Human?" against.
"""

import json
import logging
import time
from typing import List, Optional

from src.models.schemas import CoordinationOutput
from src.prompts.coordination_prompt import build_coordination_prompt
from src.utils.llm_client import call_llm

logger = logging.getLogger(__name__)

MAX_LLM_RETRIES = 2
RETRY_DELAY_SECONDS = 1.5


# call_llm is imported from src.utils.llm_client


def _call_llm_with_retries(prompt: str) -> Optional[str]:
    """Try call_llm() a few times before giving up. Returns None on total failure."""
    for attempt in range(1, MAX_LLM_RETRIES + 1):
        try:
            return call_llm(prompt)
        except Exception as e:
            logger.warning(
                "call_llm failed on attempt %d/%d: %s", attempt, MAX_LLM_RETRIES, e
            )
            if attempt < MAX_LLM_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS)
    return None


def _parse_llm_response(raw_response: str) -> Optional[dict]:
    """Strip ```json fences if present and parse. Returns None on bad JSON."""
    cleaned = raw_response.strip().removeprefix("```json").removesuffix("```").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.warning("Coordination agent got invalid JSON from LLM: %s", e)
        return None


def _templated_fallback(need_data: dict) -> CoordinationOutput:
    """
    Used when the LLM is unreachable or keeps returning bad output.
    Produces plain, functional messages so the pipeline can still reach
    the Reflection Agent and a human, instead of crashing outright.
    """
    need = need_data.get("need", "resource")
    location = need_data.get("location", "the reported location")
    quantity = need_data.get("quantity", "an unspecified quantity")
    urgency = need_data.get("urgency", "Unspecified")
    matched = need_data.get("matched_resource") or {}
    contact = need_data.get("citizen_contact", "unknown")

    volunteer_message = (
        f"[AUTO] {urgency} priority: please deliver {quantity} of {need} "
        f"to {location}. Coordinate ETA and confirm on arrival."
    )
    ngo_message = (
        f"[AUTO] Request logged for {quantity} of {need} at {location} "
        f"(urgency: {urgency}). Matched resource: {matched.get('name', 'N/A')}. "
        "Please confirm availability or escalate if unavailable."
    )
    citizen_message = (
        f"[AUTO] We've received your request for {need} and are coordinating "
        f"a response. A volunteer/NGO team will reach {location} shortly. "
        f"We may contact you at {contact} for updates."
    )

    return CoordinationOutput(
        complete=False,
        missing_fields=["llm_generated_content"],
        volunteer_message=volunteer_message,
        ngo_message=ngo_message,
        citizen_message=citizen_message,
    )


def run_coordination_agent(need_data: dict) -> CoordinationOutput:
    """
    Main entry point for the Coordination Agent.

    Input: need_data (dict) -- output that has already passed through
    Extraction, Urgency Assessment, and Resource Matching agents.

    Output: a CoordinationOutput object containing the three drafted
    messages, ready to be shown to the Reflection Agent for review before
    human approval and dispatch. Always returns a valid CoordinationOutput
    -- never raises -- so a flaky LLM call can't take down the pipeline.
    If missing_fields is non-empty (either because the model flagged
    incomplete input, or because the LLM itself failed), the Reflection
    Agent should treat this as "Needs Human" by default.
    """
    prompt = build_coordination_prompt(need_data)
    raw_response = _call_llm_with_retries(prompt)

    if raw_response is None:
        logger.warning("LLM unavailable after retries; using templated fallback.")
        return _templated_fallback(need_data)

    parsed = _parse_llm_response(raw_response)
    if parsed is None:
        logger.warning("LLM returned unparseable JSON; using templated fallback.")
        return _templated_fallback(need_data)

    try:
        result = CoordinationOutput(**parsed)
    except Exception as e:
        logger.warning("LLM JSON failed schema validation (%s); using templated fallback.", e)
        return _templated_fallback(need_data)

    # If the model itself flagged incomplete input, make sure messages are
    # never silently None downstream -- Reflection Agent should still get
    # something readable, plus the explicit "Needs Human" signal.
    if not result.complete:
        logger.info("Coordination agent flagged incomplete input: %s", result.missing_fields)
        if not any([result.volunteer_message, result.ngo_message, result.citizen_message]):
            note = f"[INCOMPLETE] Missing fields: {', '.join(result.missing_fields) or 'unspecified'}."
            result.volunteer_message = result.volunteer_message or note
            result.ngo_message = result.ngo_message or note
            result.citizen_message = result.citizen_message or note

    return result


if __name__ == "__main__":
    # Quick manual test -- run this file directly to sanity-check the flow
    # once call_llm() is wired up. Without wiring, this will exercise the
    # retry + fallback path (call_llm always raises NotImplementedError).
    logging.basicConfig(level=logging.INFO)

    example_need = {
        "need": "water",
        "location": "Sector 5, Riverside colony",
        "quantity": "20 people",
        "urgency": "High",
        "matched_resource": {
            "name": "Team Alpha",
            "type": "volunteer",
            "contact": "9876543210",
            "eta_minutes": 40,
        },
        "citizen_contact": "9123456780",
    }

    result = run_coordination_agent(example_need)
    print(result.model_dump_json(indent=2))
