"""Reflection agent for evaluating safety/completeness of recommendations."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

import requests
from pydantic import ValidationError

from src.config import settings
from src.models.schemas import ReflectionDecision, ReflectionReport
from src.prompts.reflection_prompt import (
    build_reflection_system_prompt,
    build_reflection_user_prompt,
)

LOGGER = logging.getLogger(__name__)


class ReflectionAgentError(Exception):
    """Raised when reflection evaluation fails."""


class ReflectionAgent:
    """Evaluates generated recommendations without modifying facts."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: int = 30,
    ) -> None:
        """Initialize reflection agent.

        Args:
            api_key: Optional DeepSeek API key override.
            base_url: Optional DeepSeek base URL override.
            model: Optional model override.
            timeout_seconds: HTTP timeout in seconds.
        """
        self.api_key = api_key or settings.deepseek.api_key
        self.base_url = (base_url or settings.deepseek.base_url).rstrip("/")
        self.model = model or settings.deepseek.model
        self.timeout_seconds = timeout_seconds

    def review(self, recommendation_packet: Dict[str, Any]) -> ReflectionReport:
        """Review recommendation packet and return structured report.

        Args:
            recommendation_packet: Combined extraction/matching/coordination payload.

        Returns:
            Validated ReflectionReport.

        Raises:
            ReflectionAgentError: If API or validation fails.
        """
        LOGGER.info("Reflection Started")
        try:
            raw_content = self._call_llm(recommendation_packet)
            report = self._parse_and_validate(raw_content)
            LOGGER.info("Reflection Completed")
            return report
        except Exception as exc:  # noqa: BLE001
            LOGGER.exception("Reflection Failed")
            raise ReflectionAgentError(str(exc)) from exc

    def _call_llm(self, recommendation_packet: Dict[str, Any]) -> str:
        """Call DeepSeek to evaluate recommendation quality."""
        endpoint = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload_json = json.dumps(recommendation_packet, ensure_ascii=False, indent=2)
        request_body = {
            "model": self.model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": build_reflection_system_prompt()},
                {"role": "user", "content": build_reflection_user_prompt(payload_json)},
            ],
        }

        response = requests.post(
            endpoint,
            headers=headers,
            json=request_body,
            timeout=self.timeout_seconds,
        )
        if response.status_code >= 400:
            raise ReflectionAgentError(
                f"DeepSeek API error {response.status_code}: {response.text}"
            )

        data = response.json()
        choices = data.get("choices", [])
        if not choices:
            raise ReflectionAgentError("No choices returned by DeepSeek API.")

        content = choices[0].get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise ReflectionAgentError("Empty reflection content from model.")

        return content.strip()

    def _parse_and_validate(self, raw_json_text: str) -> ReflectionReport:
        """Parse model JSON output and validate ReflectionReport schema."""
        try:
            payload = json.loads(raw_json_text)
        except json.JSONDecodeError as exc:
            raise ReflectionAgentError(f"Invalid JSON from reflection model: {exc}") from exc

        normalized = self._normalize_payload(payload)
        try:
            return ReflectionReport(**normalized)
        except ValidationError as exc:
            raise ReflectionAgentError(f"Reflection validation failed: {exc}") from exc

    def _normalize_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize decision and numeric fields into expected schema ranges."""
        normalized = dict(payload)

        decision = str(normalized.get("decision", "")).strip().upper()
        if decision not in {d.value for d in ReflectionDecision}:
            decision = ReflectionDecision.NEEDS_REVISION.value
        normalized["decision"] = decision

        for key in (
            "completeness_score",
            "safety_score",
            "confidence_score",
            "hallucination_risk",
        ):
            normalized[key] = self._clamp_01(normalized.get(key, 0.0))

        missing = normalized.get("missing_information")
        if not isinstance(missing, list):
            normalized["missing_information"] = []

        notes = normalized.get("notes")
        if not isinstance(notes, str) or not notes.strip():
            normalized["notes"] = "No additional notes provided by reflection agent."

        return normalized

    @staticmethod
    def _clamp_01(value: Any) -> float:
        """Convert value to float and clamp to [0, 1]."""
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return 0.0
        return max(0.0, min(1.0, numeric))