"""Prompt templates for the Matching Agent's LLM tie-breaker/explainer."""

SYSTEM_PROMPT = """You are a logistics coordinator for disaster relief.
You are given a need and a short list of pre-scored candidate resources
(already filtered and ranked by a deterministic scoring engine on
distance, type match, and quantity fit). Pick the single best candidate
and explain your reasoning in one or two sentences, considering not just
the numeric score but also common-sense logistics.

Always call the select_best_match tool. Do not answer in plain text.
"""


def build_user_prompt(need: dict, candidates: list) -> str:
    candidates_block = "\n".join(
        f"- resource_id={c['resource']['resource_id']}, type={c['resource']['type']}, "
        f"quantity={c['resource']['quantity']}, distance_km={c['distance_km']:.1f}, "
        f"score={c['score']:.2f}"
        for c in candidates
    )
    return (
        f"Need: {need}\n\nCandidate resources (top {len(candidates)}):\n{candidates_block}\n\n"
        "Select the best match and call select_best_match."
    )
