from __future__ import annotations

from enum import Enum
from typing import Final

class ResourceCategory(str, Enum):
     FOOD = "Food"
     WATER = "Water"
     SHELTER = "Shelter"
     MEDICINE = "Medicine"
     TRANSPORTATION = "Transportation"
     OTHER = "Other"

class UrgencyLevel(str, Enum):
     LOW = "LOW"
     MEDIUM = "MEDIUM"
     HIGH = "HIGH"
     CRITICAL = "CRITICAL"

class ReflectionDecision(str, Enum):
     PASS = "PASS"
     NEEDS_REVISION = "NEEDS_REVISION"
     ESCALATE_TO_HUMAN = "ESCALATE_TO_HUMAN"

class LogStep(str, Enum):
     EXTRACTION = "Extraction"
     MATCHING = "Matching"
     COORDINATION = "Coordination"
     REFLECTION = "Reflection"
     HUMAN_APPROVAL = "HumanApproval"

MISSING_FIELD_KEYS: Final[tuple[str, ...]] = (
     "location",
     "category",
     "affected_people",
     "requested_resources",
     "contact",
     "urgency",
)

NEEDS_CSV_REQUIRED_COLUMNS: Final[tuple[str, ...]] = (
     "Request ID",
     "Location",
     "Category",
     "Quantity",
     "Urgency",
     "Contact",
     "Status",
)

RESOURCES_CSV_REQUIRED_COLUMNS: Final[tuple[str, ...]] = (
     "Resource ID",
     "Volunteer",
     "NGO",
     "Category",
     "Available Quantity",
     "Location",
     "Availability",
     "Contact",
)

LOG_STATUS_STARTED: Final[str] = "Started"
LOG_STATUS_COMPLETED: Final[str] = "Completed"
LOG_STATUS_FAILED: Final[str] = "Failed"


# --- v1 pipeline constants (used by extraction, matching, guardrails) -----

NEED_TYPES = [
    "water", "food", "shelter", "medical", "clothing",
    "rescue", "power", "sanitation", "transport", "other",
]

URGENCY_LEVELS = ["low", "medium", "high", "critical"]

RESOURCE_STATUS = ["available", "reserved", "dispatched", "depleted"]

NEED_STATUS = ["open", "matched", "dispatched", "resolved"]

URGENCY_WEIGHT = {"low": 1, "medium": 2, "high": 3, "critical": 4}

# Small shared gazetteer of known operational locations (used by both the
# rule-based extractor and the geocoding tool so the two stay consistent).
KNOWN_LOCATIONS = {
    "manali": (32.2432, 77.1892),
    "mandi": (31.7084, 76.9319),
    "shimla": (31.1048, 77.1734),
    "kullu": (31.9576, 77.1095),
    "dharamshala": (32.2190, 76.3234),
    "chennai": (13.0827, 80.2707),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.7041, 77.1025),
    "kolkata": (22.5726, 88.3639),
    "bengaluru": (12.9716, 77.5946),
}