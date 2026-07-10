from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from src.utils.constants import NEED_TYPES, URGENCY_LEVELS, RESOURCE_STATUS

class UrgencyLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class ReflectionDecision(str, Enum):
    PASS = "PASS"
    NEEDS_REVISION = "NEEDS_REVISION"
    ESCALATE_TO_HUMAN = "ESCALATE_TO_HUMAN"

class ResourceCategory(str, Enum):
    FOOD = "Food"
    WATER = "Water"
    SHELTER = "Shelter"
    MEDICINE = "Medicine"
    TRANSPORTATION = "Transportation"
    OTHER = "Other"

class MissingField(str, Enum):
    LOCATION = "location"
    CATEGORY = "category"
    AFFECTED_PERSONS = "affected_persons"
    REQUESTED_RESOURCES = "requested_resources"
    CONTACT = "contact"
    URGENCY = "urgency"

class EmergencyRequest(BaseModel):
    request_text: str = Field(..., min_length = 5, description = "Original user emergency message.")
    source: str = Field(default = "streamlit_form", description = "Input source identifier.")

class ExtractionResult(BaseModel):
    location: Optional[str] = Field(default = None, description = "Detected location.")
    category: Optional[ResourceCategory] = Field(default = None, description = "Primary request category.")
    affected_persons: Optional[int] = Field(default = None, ge = 1, description = "Estimated number of affected persons.")
    requested_resources: List[ResourceCategory] = Field(
        default_factory = list,
        description = "List of requested resource categories.",
    )
    urgency: Optional[UrgencyLevel] = Field(default = None, description = "Estimated urgency level.")
    contact: Optional[str] = Field(default = None, description = "Detected contact detail.")
    missing_fields: List[MissingField] = Field(
        default_factory = list,
        description = "Fields still missing after extraction.",
    )
    extraction_confidence: float = Field(
        ...,
        ge = 0.0,
        le = 1.0,
        description = "Confidence score for extraction quality.",
    )

    @field_validator("requested_resources")
    @classmethod
    def ensure_unique_requested_resources(
        cls, value: List[ResourceCategory]
    ) -> List[ResourceCategory]:
        seen: set[ResourceCategory] = set()
        unique_items: List[ResourceCategory] = []
        for item in value:
            if item not in seen:
                unique_items.append(item)
                seen.add(item)
        return unique_items

class NeedRecord(BaseModel):
    request_id: str = Field(..., min_length = 1)
    location: str = Field(..., min_length = 1)
    category: ResourceCategory
    quantity: int = Field(..., ge = 1)
    urgency: UrgencyLevel
    contact: str = Field(..., min_length = 1)
    status: str = Field(..., min_length = 1)

class ResourceRecord(BaseModel):
    resource_id: str = Field(..., min_length = 1)
    volunteer: Optional[str] = None
    ngo: Optional[str] = None
    category: ResourceCategory
    available_quantity: int = Field(..., ge = 0)
    location: str = Field(..., min_length = 1)
    availability: str = Field(..., min_length = 1)
    contact: str = Field(..., min_length = 1)

class MatchScoreBreakdown(BaseModel):
    category_match: float = Field(..., ge = 0.0, le = 1.0)
    location_match: float = Field(..., ge = 0.0, le = 1.0)
    availability_score: float = Field(..., ge = 0.0, le = 1.0)
    urgency_compatibility: float = Field(..., ge = 0.0, le = 1.0)
    final_weighted_score: float = Field(..., ge = 0.0, le = 1.0)

class ResourceMatch(BaseModel):
    resource: ResourceRecord
    score_breakdown: MatchScoreBreakdown
    confidence: float = Field(..., ge = 0.0, le = 1.0)
    rationale: str = Field(..., min_length = 5)

class MatchingResult(BaseModel):
    request_summary: ExtractionResult
    matches: List[ResourceMatch] = Field(default_factory = list)
    total_candidates_considered: int = Field(..., ge = 0)
    total_matches_returned: int = Field(..., ge = 0)

    @field_validator("total_matches_returned")
    @classmethod
    def validate_match_count(cls, value: int, info) -> int:
        matches = info.data.get("matches", [])
        if value != len(matches):
            raise ValueError("total_matches_returned must equal len(matches).")
        return value
    
class CoordinationOutput(BaseModel):
    complete: bool
    missing_fields: List[str] = Field(default_factory = list)
    volunteer_message: Optional[str] = None
    ngo_message: Optional[str] = None
    citizen_message: Optional[str] = None

    citizen_response: Optional[str] = Field(default = None, min_length = 10)
    volunteer_instructions: Optional[str] = Field(default = None, min_length = 10)
    ngo_coordination_summary: Optional[str] = Field(default = None, min_length = 10)
    human_approval_checklist: List[str] = Field(default_factory = list)

class ReflectionOutput(BaseModel):
    decision: ReflectionDecision
    completeness_score: float = Field(..., ge = 0.0, le = 1.0)
    safety_score: float = Field(..., ge = 0.0, le = 1.0)
    confidence_score: float = Field(..., ge = 0.0, le = 1.0)
    hallucination_risk: float = Field(..., ge = 0.0, le = 1.0)
    missing_information: List[str] = Field(default_factory = list)
    notes: str = Field(..., min_length = 5)

class AgentExecutionLog(BaseModel):
    step: str = Field(..., min_length = 2)
    status: str = Field(..., min_length = 2, description = "e.g., STARTED, COMPLETED, FAILED")
    message: str = Field(..., min_length = 2)
    timestamp_iso: str = Field(..., min_length = 10)


# --- Alias: reflection_agent.py and response_models.py import this name ---
ReflectionReport = ReflectionOutput


# --- v1 pipeline schemas (used by extraction, matching, database agents) ---

class ExtractedNeed(BaseModel):
    need_type: str = Field(description="One of the canonical need categories")
    quantity: int = Field(ge=1, description="Estimated number of people/units affected")
    location: str = Field(description="Free-text location mentioned in the report")
    urgency: str = Field(description="low | medium | high | critical")
    summary: str = Field(description="One-sentence plain summary of the need")
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)

    @field_validator("need_type")
    @classmethod
    def check_need_type(cls, v):
        v = v.lower().strip()
        return v if v in NEED_TYPES else "other"

    @field_validator("urgency")
    @classmethod
    def check_urgency(cls, v):
        v = v.lower().strip()
        return v if v in URGENCY_LEVELS else "medium"


class ReflectionResult(BaseModel):
    is_valid: bool
    confidence: float = Field(ge=0.0, le=1.0)
    issues: List[str] = Field(default_factory=list)
    corrected: Optional[ExtractedNeed] = None


class Resource(BaseModel):
    resource_id: str
    type: str
    quantity: int
    location: str
    lat: float
    lon: float
    status: str = "available"

    @field_validator("status")
    @classmethod
    def check_status(cls, v):
        v = v.lower().strip()
        return v if v in RESOURCE_STATUS else "available"


class Need(BaseModel):
    need_id: str
    need_type: str
    quantity: int
    location: str
    lat: float = 0.0
    lon: float = 0.0
    urgency: str = "medium"
    status: str = "open"


class MatchCandidate(BaseModel):
    resource: Resource
    distance_km: float
    score: float
    rationale: str = ""


class MatchResult(BaseModel):
    need: ExtractedNeed
    candidates: List[MatchCandidate] = Field(default_factory=list)
    best_match: Optional[MatchCandidate] = None
    matched: bool = False


class CoordinationPlan(BaseModel):
    action_summary: str
    dispatch_instructions: str
    priority: str
    contacts_to_notify: List[str] = Field(default_factory=list)


class PipelineResult(BaseModel):
    session_id: str
    raw_input: str
    extraction: Optional[ExtractedNeed] = None
    reflection: Optional[ReflectionResult] = None
    match: Optional[MatchResult] = None
    coordination: Optional[CoordinationPlan] = None
    success: bool = False
    used_fallback: bool = False
    errors: List[str] = Field(default_factory=list)
    latency_ms: float = 0.0