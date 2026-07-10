from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Iterable, Mapping, Sequence, TypeVar

TEnum = TypeVar("TEnum", bound = Enum)

def _safe_json_loads(raw_text: str, default: Any = None) -> Any:
     try:
          return json.loads(raw_text)
     except (TypeError, ValueError, json.JSONDecodeError):
          return default
     
def utc_now_iso() -> str:
     return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def normalize_whitespace(text: str) -> str:
     return re.sub(r"\s+", " ", (text or "")).strip()

def normalize_text_lower(text: str) -> str:
     return normalize_whitespace(text).lower()

def is_null_or_empty(value: Any) -> bool:
     if value is None:
          return True
     if isinstance(value, str):
          return value.strip() == ""
     if isinstance(value, (Sequence, Mapping, set, frozenset)) and not isinstance(value, (str, bytes, bytearray)):
          return len(value) == 0
     return False

def clamp_confidence(value: Any, default: float = 0.0) -> float:
     try:
          numeric = float(value)
     except (TypeError, ValueError):
          numeric = float(default)
     return max(0.0, min(1.0, numeric))

def clean_dict(
          data: Mapping[str, Any],
          *,
          drop_none: bool = True,
          drop_empty_strings: bool = True,
          drop_empty_collections: bool = False,
) -> dict[str, Any]:
     cleaned: dict[str, Any] = {}
     for key, value in data.items():
          if drop_none and value is None:
               continue
          if drop_empty_strings and isinstance(value, str) and value.strip() == "":
               continue
          if drop_empty_collections and isinstance(value, (list, dict, set, tuple)) and len(value) == 0:
               continue
          cleaned[key] = value
     return cleaned

def to_enum_value(value: Any, enum_cls: type[TEnum], default: TEnum | None = None) -> str | None:
     if value is None:
          return default.value if default else None
     
     text = str(value).strip()
     if not text:
          return default.value if default else None
     
     for member in enum_cls:
          if str(member.value).lower() == text.lower():
               return str(member.value)
          
     for member in enum_cls:
          if member.name.lower() == text.lower():
               return str(member.value)
          
     return default.value if default else None

def to_allowed_value(value: Any, allowed_values: Iterable[str], default: str | None = None) -> str | None:
     if value is None:
          return default
     
     text = str(value).strip().lower()
     allowed_list = list(allowed_values)
     for candidate in allowed_list:
          if candidate.lower() == text:
               return candidate
     return default

def unique_preserve_order(items: Iterable[Any]) -> list[Any]:
     seen: set[Any] = set()
     unique_items: list[Any] = []
     for item in items:
          if item not in seen:
               unique_items.append(item)
               seen.add(item)
     return unique_items


# --- v1 helper functions (used by matching, workflow, guardrails) ----------

import math
import uuid


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two lat/lon points, in kilometres."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def extract_json_block(text: str):
    """
    Robustly pull a JSON object out of an LLM text response, tolerating
    markdown code fences, leading/trailing prose, or minor formatting noise.
    Returns a dict, or None if nothing parseable was found.
    """
    if not text:
        return None
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidate = fenced.group(1) if fenced else None
    if not candidate:
        brace = re.search(r"\{.*\}", text, re.DOTALL)
        candidate = brace.group(0) if brace else None
    if not candidate:
        return None
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        cleaned = re.sub(r",\s*([}\]])", r"\1", candidate)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return None


def truncate(text: str, max_chars: int) -> str:
    if text is None:
        return ""
    return text if len(text) <= max_chars else text[:max_chars] + " …[truncated]"


def new_session_id() -> str:
    return uuid.uuid4().hex[:12]