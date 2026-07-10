"""
Extraction Agent: turns a raw field report into a structured ExtractedNeed.
Uses the LLM (forced tool call) when available, and falls back to the
deterministic rule-based extractor in guardrails.py otherwise.
"""
from src.models.schemas import ExtractedNeed
from src.prompts import extraction_prompt
from src.tools.definitions import RECORD_EXTRACTED_NEED
from src.utils import guardrails
from src.utils.llm_client import call_with_tool


class ExtractionAgent:
    def run(self, report_text: str) -> tuple:
        """Returns (ExtractedNeed, used_fallback: bool, error: str|None)."""
        payload = call_with_tool(
            system=extraction_prompt.SYSTEM_PROMPT,
            user_message=extraction_prompt.build_user_prompt(report_text),
            tool=RECORD_EXTRACTED_NEED,
        )
        if payload is None:
            need = guardrails.rule_based_extraction(report_text)
            return need, True, "LLM unavailable or did not return a tool call; used rule-based fallback."

        need, err = guardrails.validate_extraction(payload)
        if need is None:
            fallback = guardrails.rule_based_extraction(report_text)
            return fallback, True, err
        return need, False, None
