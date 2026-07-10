"""
Orchestration layer: wires extraction -> reflection -> matching ->
coordination into one pipeline, with guardrails and fallbacks at every
stage so a single bad LLM call never crashes the whole run.

Adapts to the actual agent interfaces present in the main tree:
  - ExtractionAgent        (v1 interface: tool-forced structured output)
  - ReflectionAgent        (main-tree DeepSeek-based, optional)
  - MatchingAgent          (v1 interface: deterministic + LLM tie-break)
  - run_coordination_agent (Chesta's function-based interface)
"""
import logging
import time

from src import config
from src.agents.extraction_agent import ExtractionAgent
from src.agents.matching_agent import MatchingAgent
from src.agents.coordination_agent import run_coordination_agent
from src.database.sqlite_db import DisasterDB
from src.models.schemas import PipelineResult
from src.utils import guardrails
from src.utils.helpers import new_session_id

logger = logging.getLogger(__name__)

# The reflection agent requires DeepSeek credentials; import is optional
# so the pipeline can still run without them.
try:
    from src.agents.reflection_agent import ReflectionAgent as _ReflectionAgent
    _REFLECTION_AVAILABLE = True
except Exception:
    _ReflectionAgent = None
    _REFLECTION_AVAILABLE = False


class DisasterReliefWorkflow:
    def __init__(self, db: DisasterDB):
        self.db = db
        self.extraction_agent = ExtractionAgent()
        self.matching_agent = MatchingAgent(db)
        self._reflection_agent = None
        if _REFLECTION_AVAILABLE:
            try:
                self._reflection_agent = _ReflectionAgent()
            except Exception as exc:
                logger.warning("Reflection agent init failed (non-fatal): %s", exc)
        # Stores the last coordination output for the controller to
        # retrieve and format for the frontend.
        self._last_coordination = None

    def run(self, raw_text: str, session_id: str = None) -> PipelineResult:
        session_id = session_id or new_session_id()
        start = time.time()
        result = PipelineResult(session_id=session_id, raw_input=raw_text)
        self._last_coordination = None

        # 1. Guardrail: input validation
        try:
            clean_text = guardrails.validate_input(raw_text)
        except guardrails.GuardrailViolation as exc:
            result.errors.append(str(exc))
            result.success = False
            result.latency_ms = (time.time() - start) * 1000
            return result

        # 2. Extraction (+ retry loop driven by confidence threshold)
        used_fallback_any = False
        extracted, used_fallback, err = self.extraction_agent.run(clean_text)
        used_fallback_any = used_fallback_any or used_fallback
        if err:
            result.errors.append(err)

        attempts = 0
        while guardrails.is_low_confidence(extracted) and attempts < config.MAX_RETRIES:
            attempts += 1
            extracted, used_fallback, err = self.extraction_agent.run(clean_text)
            used_fallback_any = used_fallback_any or used_fallback
            if err:
                result.errors.append(err)

        result.extraction = extracted

        # 3. Reflection (main-tree DeepSeek agent, optional / non-fatal)
        if self._reflection_agent is not None:
            try:
                packet = extracted.model_dump()
                packet["original_text"] = clean_text
                self._reflection_agent.review(packet)
            except Exception as exc:
                result.errors.append(f"Reflection failed (non-fatal): {exc}")

        # 4. Session memory: record + duplicate check
        try:
            similar = self.db.recall_similar(
                session_id, extracted.need_type, extracted.location,
            )
            if similar:
                result.errors.append(
                    f"Note: {len(similar)} similar need(s) already logged "
                    f"this session for {extracted.need_type} in "
                    f"{extracted.location}."
                )
            self.db.remember(
                session_id, extracted.need_type, extracted.location,
                extracted.summary,
            )
        except Exception as exc:
            result.errors.append(f"Memory lookup failed non-fatally: {exc}")

        # 5. Matching (deterministic retrieval + optional LLM tie-break)
        try:
            match = self.matching_agent.run(extracted)
        except Exception as exc:
            result.errors.append(f"Matching failed: {exc}")
            match = None
        result.match = match

        # 6. Coordination (Chesta's function-based agent)
        try:
            need_data = self._build_coordination_input(extracted, match)
            self._last_coordination = run_coordination_agent(need_data)
        except Exception as exc:
            result.errors.append(f"Coordination failed: {exc}")

        result.used_fallback = used_fallback_any
        result.success = result.extraction is not None
        result.errors = list(dict.fromkeys(result.errors))  # dedupe
        result.latency_ms = (time.time() - start) * 1000
        return result

    @property
    def last_coordination(self):
        """Chesta's CoordinationOutput from the most recent run."""
        return self._last_coordination

    @staticmethod
    def _build_coordination_input(extracted, match) -> dict:
        """Convert ExtractedNeed + MatchResult -> dict for Chesta's agent."""
        need_data = {
            "need": extracted.need_type,
            "location": extracted.location,
            "quantity": str(extracted.quantity),
            "urgency": extracted.urgency.capitalize(),
            "citizen_contact": "unknown",
        }
        if match and match.best_match:
            r = match.best_match.resource
            need_data["matched_resource"] = {
                "name": r.resource_id,
                "type": r.type,
                "contact": "N/A",
                "eta_minutes": max(10, int(match.best_match.distance_km * 2)),
            }
        return need_data
