"""
Guardrails and fallback logic.

This module is the safety net of the pipeline:
  1. input validation      -> reject empty/too-long/off-topic/injection-like input
  2. schema validation      -> anything an LLM returns must pass ExtractedNeed
  3. deterministic fallback -> if the LLM is unavailable or output is unusable,
                               a keyword-based rule engine still produces a
                               usable (lower-confidence) result instead of
                               crashing the pipeline.
"""
import re
from typing import Optional, Tuple

from pydantic import ValidationError

from src import config
from src.models.schemas import ExtractedNeed
from src.utils.constants import KNOWN_LOCATIONS, NEED_TYPES, URGENCY_LEVELS

# Very small deny-list of patterns that suggest prompt-injection attempts
# embedded in third-party text (tweets, SMS, field reports) rather than
# genuine disaster-relief content.
_INJECTION_PATTERNS = [
    r"ignore (all|previous|the) instructions",
    r"system prompt",
    r"you are now",
    r"disregard your (guidelines|rules)",
]

_KEYWORD_MAP = {
    "rescue": ["trapped", "rescue", "stranded", "stuck", "rising water", "drowning"],
    "medical": ["medical", "injured", "wound", "doctor", "medicine", "hospital", "insulin"],
    "shelter": ["shelter", "homeless", "lost their home", "tent", "housing", "displaced"],
    "water": ["water", "drinking water", "clean water", "dehydrat", "thirsty"],
    "food": ["food", "hungry", "starving", "ration"],
    "clothing": ["clothing", "clothes", "blanket"],
    "power": ["power", "electricity", "generator", "blackout"],
    "sanitation": ["sanitation", "toilet", "sewage", "hygiene"],
    "transport": ["transport", "road blocked", "evacuat"],
}

# Category priority used as a tie-breaker — life-safety categories win over
# lower-stakes ones (e.g. a report mentioning both "trapped" and "water
# rising" is a rescue, not a water need).
_CATEGORY_PRIORITY = [
    "rescue", "medical", "shelter", "water", "food",
    "power", "sanitation", "transport", "clothing", "other",
]

_URGENCY_KEYWORDS = {
    "critical": ["dying", "critical", "immediately", "life-threatening", "emergency"],
    "high": ["urgent", "asap", "severe", "trapped"],
    "medium": ["need", "require", "running low"],
    "low": ["eventually", "when possible", "minor"],
}


class GuardrailViolation(Exception):
    """Raised when input fails basic safety/relevance checks."""


def validate_input(text: str) -> str:
    if not text or not text.strip():
        raise GuardrailViolation("Input is empty.")
    text = text.strip()
    if len(text) > config.MAX_INPUT_CHARS:
        raise GuardrailViolation(
            f"Input exceeds {config.MAX_INPUT_CHARS} characters; please shorten the report."
        )
    lowered = text.lower()
    for pattern in _INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            raise GuardrailViolation(
                "Input contains disallowed instruction-like content and was rejected."
            )
    return text


def validate_extraction(data: dict) -> Tuple[Optional[ExtractedNeed], Optional[str]]:
    """Try to parse LLM JSON output into ExtractedNeed. Returns (obj, error)."""
    if not data:
        return None, "Empty or unparseable extraction payload."
    try:
        return ExtractedNeed(**data), None
    except ValidationError as e:
        return None, f"Schema validation failed: {e}"


def rule_based_extraction(text: str) -> ExtractedNeed:
    """
    Deterministic fallback extractor. Used when:
      - the API key is missing (offline / demo mode), or
      - the LLM call fails, or
      - the LLM output fails schema validation twice in a row.
    Confidence is intentionally capped lower than a healthy LLM extraction
    to signal downstream that this is a lower-fidelity result.
    """
    lowered = text.lower()

    hit_counts = {
        cand_type: sum(1 for kw in keywords if kw in lowered)
        for cand_type, keywords in _KEYWORD_MAP.items()
    }
    best_hits = max(hit_counts.values())
    if best_hits == 0:
        need_type = "other"
    else:
        tied = [t for t, count in hit_counts.items() if count == best_hits]
        need_type = next((t for t in _CATEGORY_PRIORITY if t in tied), tied[0])

    urgency = "medium"
    for level in ["critical", "high", "medium", "low"]:
        if any(kw in lowered for kw in _URGENCY_KEYWORDS[level]):
            urgency = level
            break

    qty_match = re.search(r"(\d{1,6})\s*(people|families|persons|individuals)?", lowered)
    quantity = int(qty_match.group(1)) if qty_match else 1

    # First try matching a known operational location by name anywhere in
    # the text (most reliable), then fall back to a preposition-based
    # regex ("in/near/at/around X") for locations outside the gazetteer.
    location = None
    for name in KNOWN_LOCATIONS:
        if name in lowered:
            location = name.capitalize()
            break
    if location is None:
        loc_match = re.search(r"\b(?:in|near|at|around)\s+([A-Za-z][A-Za-z\s]{2,30})", text)
        location = loc_match.group(1).strip() if loc_match else "unknown"

    return ExtractedNeed(
        need_type=need_type,
        quantity=max(quantity, 1),
        location=location,
        urgency=urgency,
        summary=text[:140],
        confidence=0.35,
    )


def is_low_confidence(need: ExtractedNeed) -> bool:
    return need.confidence < config.CONFIDENCE_THRESHOLD
