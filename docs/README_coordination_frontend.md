# Coordination Agent + Frontend — Chesta's scope

This folder contains only the files owned by the Coordination Agent /
Frontend part of the project. Drop these into the full repo at the
matching paths:

```
src/agents/coordination_agent.py
src/prompts/coordination_prompt.py
app/main.py
app/pages.py
app/components.py
app/styles.py
```

## What's here

- **`src/prompts/coordination_prompt.py`** — builds the LLM prompt that
  asks for `{complete, missing_fields, volunteer_message, ngo_message,
  citizen_message}` as strict JSON.
- **`src/agents/coordination_agent.py`** — calls the LLM (via `call_llm`,
  still a placeholder — see below), validates the response against the
  `CoordinationOutput` schema, retries twice on failure, and falls back to
  templated messages if the LLM is unreachable or keeps returning bad
  output. Never raises — always returns a valid `CoordinationOutput`.
- **`app/main.py`** — Streamlit app logic. Launched via `streamlit run streamlit_app.py`.
- **`app/pages.py`** — three screens: submit a need, dashboard, review queue.
- **`app/components.py`** — reusable render functions (need cards, message
  boxes, approval buttons).
- **`app/styles.py`** — colors and CSS for urgency levels and status badges.

## Integration points for the team

1. **`call_llm()` in `coordination_agent.py` is still a placeholder.**
   Wire it up to whatever client `extraction_agent.py` / `reflection_agent.py`
   use, so all agents talk to the model the same way.

2. **`main.py` expects `src/controller.py` to expose:**
   ```python
   def run_pipeline(raw_text: str) -> dict:
       ...
   ```
   returning a dict shaped like:
   ```python
   {
       "need": str,
       "location": str,
       "quantity": str,
       "urgency": "Low" | "Medium" | "High" | "Critical",
       "citizen_contact": str,
       "matched_resource": {"name": str, "type": str, "contact": str, "eta_minutes": int} | None,
       "coordination": {  # CoordinationOutput.model_dump()
           "complete": bool,
           "missing_fields": list[str],
           "volunteer_message": str | None,
           "ngo_message": str | None,
           "citizen_message": str | None,
       },
       "status": "pending" | "needs_review" | "approved" | "dispatched",
   }
   ```
   Until `src/controller.py` exists, `main.py` automatically falls back to
   a mock pipeline (fake extraction/urgency/matching, but a **real** call
   to `run_coordination_agent`) so the frontend can be built and demoed
   independently. A sidebar warning shows when the mock is active.

3. **Reflection Agent hook:** cases where `coordination.complete` is
   `False` are surfaced in the Review Queue page automatically (status
   `needs_review`). If the Reflection Agent should be the one deciding
   `needs_review` vs `pending`, that logic can move from `app.py`'s mock
   pipeline into `src/controller.py` once it's ready — the frontend just
   reads whatever `status` the pipeline sets.

## Running standalone (before integration)

```
pip install streamlit pydantic
streamlit run streamlit_app.py
```

The mock pipeline will simulate extraction/urgency/matching and exercise
the real coordination agent's fallback path (since `call_llm` isn't wired
up yet, every run currently uses the templated fallback messages — this
is expected until step 1 above is done).
