"""
High-level facade used by the Streamlit frontend.  Keeps app/ code free
of any knowledge of agents, prompts, or the database schema.

Exposes ``run_pipeline(raw_text) -> dict`` for app/main.py.
"""
import logging

from src import config
from src.database.csv_loader import seed_if_empty
from src.database.logger import log_pipeline_run
from src.database.sqlite_db import DisasterDB
from src.workflow import DisasterReliefWorkflow

logger = logging.getLogger(__name__)


class DisasterReliefController:
    def __init__(self):
        self.db = DisasterDB()
        seed_if_empty(self.db)
        self.workflow = DisasterReliefWorkflow(self.db)

    def submit_report(self, text: str, session_id: str = None):
        result = self.workflow.run(text, session_id=session_id)
        log_pipeline_run(self.db, result)
        return result

    def get_resources(self):
        return self.db.get_resources()

    def get_logs(self, limit: int = 200):
        return self.db.get_logs(limit=limit)

    def is_live_mode(self) -> bool:
        return config.LIVE_MODE


# --- Module-level entry point for the frontend ----------------------------

_controller = None


def _get_controller():
    global _controller
    if _controller is None:
        _controller = DisasterReliefController()
    return _controller


def run_pipeline(raw_text: str) -> dict:
    """
    Entry point imported by ``app/main.py``.

    Returns a dict matching the shape the Streamlit frontend expects::

        {
            "need", "location", "quantity", "urgency", "citizen_contact",
            "matched_resource", "coordination", "status"
        }
    """
    ctrl = _get_controller()
    result = ctrl.submit_report(raw_text)
    coordination = ctrl.workflow.last_coordination

    extraction = result.extraction
    match_result = result.match

    need = extraction.need_type if extraction else "unknown"
    location = extraction.location if extraction else "unknown"
    quantity = str(extraction.quantity) if extraction else "unspecified"
    urgency = (
        (extraction.urgency or "medium").capitalize()
        if extraction
        else "Medium"
    )

    matched_resource = None
    if match_result and match_result.best_match:
        r = match_result.best_match.resource
        matched_resource = {
            "name": r.resource_id,
            "type": r.type,
            "contact": "N/A",
            "eta_minutes": max(
                10, int(match_result.best_match.distance_km * 2)
            ),
        }

    coord_dict = coordination.model_dump() if coordination else None

    status = "pending"
    if coordination and not coordination.complete:
        status = "needs_review"

    return {
        "need": need,
        "location": location,
        "quantity": quantity,
        "urgency": urgency,
        "citizen_contact": "unknown",
        "matched_resource": matched_resource,
        "coordination": coord_dict,
        "status": status,
    }
