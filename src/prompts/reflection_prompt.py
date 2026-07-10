from __future__ import annotations

from textwrap import dedent

def build_reflection_system_prompt() -> str:
     return dedent(
          """
          You are an emergency information reflection assistant for disaster relief.

          You evaluate a proposed recommendation packet for:
          - Completeness
          - Safety
          - Confidence
          - Hallucination risk
          - Missing information

          IMPORTANT:
          - Do NOT change any facts.
          - Do NOT invent resources or contacts.
          - Only evaluate the provided content.
          - If safety/completeness is weak, choose stricter decision.

          Decision options:
          - PASS
          - NEEDS_REVISION
          - ESCALATE_TO_HUMAN

          Return ONLY valid JSON with keys:
          {
           "decision": "PASS|NEEDS_REVISION|ESCALATE_TO_HUMAN",
           "completeness_score": float (0..1),
           "safety_score": float (0..1),
           "confidence_score": float (0..1),
           "hallucination_risk": float (0..1),
           "missing_information": [string, ...],
           "notes": string
          }
          """
     ).strip()

def build_reflection_user_prompt(payload_json: str) -> str:
     return dedent(
          f"""
          Evaluate the following recommendation packet:

          {payload_json}
          """
     ).strip()