"""
Thin wrapper around the DeepSeek API shared by all agents.

Uses the OpenAI-compatible ``/chat/completions`` endpoint via ``requests``
(no extra SDK needed).  Centralising this makes it trivial to swap models,
add retries, or mock the client entirely for tests.
"""
import json
import logging
from typing import Any, Dict, List, Optional

import requests

from src import config

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _to_openai_tool(tool_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Convert an Anthropic-style tool dict to the OpenAI function-calling format.

    Anthropic format::
        {"name": ..., "description": ..., "input_schema": {...}}

    OpenAI format::
        {"type": "function", "function": {"name": ..., "description": ..., "parameters": {...}}}
    """
    return {
        "type": "function",
        "function": {
            "name": tool_dict["name"],
            "description": tool_dict.get("description", ""),
            "parameters": tool_dict.get("input_schema", {}),
        },
    }


def _post_chat(
    messages: List[Dict[str, Any]],
    tools: Optional[List[Dict[str, Any]]] = None,
    tool_choice: Any = "auto",
) -> Dict[str, Any]:
    """Low-level POST to the DeepSeek /chat/completions endpoint.

    Returns the parsed JSON response body, or raises on HTTP / network error.
    """
    endpoint = f"{config.DEEPSEEK_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config.DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    body: Dict[str, Any] = {
        "model": config.DEEPSEEK_MODEL,
        "max_tokens": config.MAX_TOKENS,
        "temperature": 0.0,
        "messages": messages,
    }
    if tools:
        body["tools"] = tools
        body["tool_choice"] = tool_choice

    resp = requests.post(endpoint, headers=headers, json=body, timeout=60)
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# Public API — preserved interfaces so no other module needs to change
# ---------------------------------------------------------------------------

def get_client():
    """Return a truthy sentinel when the LLM is configured, else None.

    Kept for backward compatibility — callers that check
    ``if get_client() is None`` still work.
    """
    if not config.LIVE_MODE:
        return None
    return True  # sentinel; actual HTTP calls go through _post_chat


def call_llm(prompt: str) -> str:
    """Simple single-turn text completion (no tool use).

    Used by the coordination agent for free-form JSON generation.
    Raises ``RuntimeError`` if the API key is missing or the call fails.
    """
    if not config.LIVE_MODE:
        raise RuntimeError("DeepSeek LLM client is unavailable (config.LIVE_MODE is False).")

    messages = [{"role": "user", "content": prompt}]
    data = _post_chat(messages)

    choices = data.get("choices", [])
    if not choices:
        raise RuntimeError("DeepSeek API returned no choices.")
    content = choices[0].get("message", {}).get("content", "")
    return content


def call_with_tool(
    system: str,
    user_message: str,
    tool: Dict[str, Any],
    extra_tools: Optional[List[Dict[str, Any]]] = None,
    tool_executor=None,
    max_turns: int = 3,
) -> Optional[Dict[str, Any]]:
    """Send a message to DeepSeek, forcing/allowing it to call ``tool``
    (the "recorder" tool whose input is the structured answer we want)
    and, optionally, a set of ``extra_tools`` it may call first to gather
    information (an agentic loop up to ``max_turns``).

    Returns the arguments dict of the first ``tool`` call the model makes,
    or ``None`` if the model never called it (caller should fall back).
    """
    if not config.LIVE_MODE:
        return None

    # Convert all tools to OpenAI format
    openai_tools = [_to_openai_tool(tool)] + [
        _to_openai_tool(t) for t in (extra_tools or [])
    ]

    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_message},
    ]

    for _ in range(max_turns):
        try:
            data = _post_chat(
                messages,
                tools=openai_tools,
                tool_choice="required",
            )
        except Exception as exc:
            logger.warning("DeepSeek API call failed: %s", exc)
            return None

        choice = data.get("choices", [{}])[0]
        msg = choice.get("message", {})
        tool_calls = msg.get("tool_calls") or []

        # Check if the target recorder tool was called
        for tc in tool_calls:
            fn = tc.get("function", {})
            if fn.get("name") == tool["name"]:
                try:
                    return json.loads(fn.get("arguments", "{}"))
                except json.JSONDecodeError:
                    logger.warning("Failed to parse tool arguments as JSON")
                    return None

        # No tool calls at all → give up
        if not tool_calls:
            return None

        # Model called an "action" tool (e.g. get_available_resources) —
        # execute it and feed the result back for another turn.
        # Build the assistant message with tool_calls for the conversation
        assistant_msg: Dict[str, Any] = {"role": "assistant", "content": msg.get("content") or ""}
        assistant_msg["tool_calls"] = tool_calls
        messages.append(assistant_msg)

        for tc in tool_calls:
            fn = tc.get("function", {})
            fn_name = fn.get("name", "")
            try:
                fn_args = json.loads(fn.get("arguments", "{}"))
            except json.JSONDecodeError:
                fn_args = {}

            if tool_executor:
                result = tool_executor(fn_name, fn_args)
            else:
                result = {"error": "no executor configured"}

            messages.append({
                "role": "tool",
                "tool_call_id": tc.get("id", ""),
                "content": json.dumps(result) if isinstance(result, dict) else str(result),
            })

    return None
