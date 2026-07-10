"""
Matching Agent: retrieves candidate resources deterministically, then
(optionally) asks the LLM to pick/explain the single best one among the
top candidates — a hybrid retrieval + LLM-reasoning approach.
"""
from src.database.sqlite_db import DisasterDB
from src.matching.matcher import find_matches
from src.models.schemas import ExtractedNeed, MatchResult
from src.prompts import matching_prompt
from src.tools.definitions import SELECT_BEST_MATCH
from src.utils.llm_client import call_with_tool


class MatchingAgent:
    def __init__(self, db: DisasterDB):
        self.db = db

    def run(self, need: ExtractedNeed) -> MatchResult:
        resources = self.db.get_resources()
        candidates, _ = find_matches(need, resources)

        if not candidates:
            return MatchResult(need=need, candidates=[], best_match=None, matched=False)

        best = candidates[0]
        if len(candidates) > 1:
            payload = call_with_tool(
                system=matching_prompt.SYSTEM_PROMPT,
                user_message=matching_prompt.build_user_prompt(
                    need.model_dump(), [c.model_dump() for c in candidates]
                ),
                tool=SELECT_BEST_MATCH,
            )
            if payload and payload.get("resource_id"):
                chosen = next(
                    (c for c in candidates if c.resource.resource_id == payload["resource_id"]),
                    None,
                )
                if chosen:
                    chosen.rationale = payload.get("rationale", "")
                    best = chosen
        if not best.rationale:
            best.rationale = (
                f"Highest deterministic score ({best.score}) among {len(candidates)} "
                f"candidates within range ({best.distance_km} km away)."
            )

        return MatchResult(need=need, candidates=candidates, best_match=best, matched=True)
