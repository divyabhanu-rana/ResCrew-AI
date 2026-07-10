# Disaster Relief Agent — Technical Report

## Problem
During disasters, need reports arrive as unstructured, noisy text (tweets,
SMS, radio) far faster than they can be manually triaged and matched to
available relief resources. This system automates that triage-and-match
loop while keeping a human-reviewable audit trail.

## Pipeline stages
1. **Extraction** — structured need (type, quantity, location, urgency)
   pulled from raw text via a tool-forced LLM call, with a deterministic
   keyword-based fallback.
2. **Reflection** — a second LLM pass (or confidence heuristic offline)
   critiques the extraction; low-confidence/invalid results trigger a
   bounded retry loop.
3. **Matching** — hard filters (type, availability, radius) followed by a
   weighted score (proximity, quantity fit, urgency) select top candidates;
   an LLM tie-breaker picks and explains the final choice.
4. **Coordination** — a dispatch plan (who moves what, from where, to
   where, priority, contacts) is generated, with a templated fallback.
5. **Logging & evaluation** — every run is persisted to SQLite and
   exportable as a CSV with a blank column for human correctness review.

## Guardrails
- Input length limits and prompt-injection pattern rejection before any
  LLM call.
- Pydantic schema validation on every structured LLM output.
- Two independent fallback paths (no-API-key, and failed-validation) both
  route to the same rule-based extractor for consistent degraded behavior.

## Limitations / future work
- Geocoding uses a small offline gazetteer; a production system would call
  a real geocoding API.
- The reflection agent currently reviews single extractions; a richer
  version could cross-check against the session's full report history.
- No authentication/authorization layer — out of scope for this prototype.
