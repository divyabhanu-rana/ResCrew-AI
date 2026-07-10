from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from src.models.schemas import (
     AgentExecutionLog,
     CoordinationOutput,
     ExtractionResult,
     MatchingResult,
     ReflectionReport,
)

class WorkflowState(BaseModel):
     extraction_result: Optional[ExtractionResult] = None
     matching_result: Optional[MatchingResult] = None
     coordination_output: Optional[CoordinationOutput] = None
     reflection_report: Optional[ReflectionReport] = None
     logs: List[AgentExecutionLog] = Field(default_factory=list)

class WorkflowResponse(BaseModel):
     status: str = Field(..., description = "SUCCESS, NEEDS_HUMAN_APPROVAL, FAILED")
     message: str = Field(..., min_length = 3)
     state: WorkflowState

class HumanApprovalDecision(BaseModel):
     approved: bool
     reviewer_name: Optional[str] = None
     reviewer_notes: Optional[str] = None

class FinalRecommendation(BaseModel):
     approved: bool
     summary: str = Field(..., min_length = 5)
     action_items: List[str] = Field(default_factory = list)
     escalation_required: bool = False