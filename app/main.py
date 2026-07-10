"""
main.py

Main Streamlit entrypoint. Run with:

    streamlit run streamlit_app.py

INTEGRATION NOTE FOR THE TEAM:
This tries to import the real pipeline from src.controller. Until that
module (and matching_agent.py / extraction_agent.py / reflection_agent.py)
are ready, it falls back to a mock pipeline defined below, so the frontend
can be built, demoed, and tested independently. Once src/controller.py
exposes `run_pipeline(raw_text: str) -> dict`, this file needs no changes
-- the import will just succeed and the mock stops being used.
"""

import random

import streamlit as st

from app.pages import page_dashboard, page_review_queue, page_submit_need
from app.styles import inject_base_css

try:
    from src.controller import run_pipeline  # real pipeline, once available
    PIPELINE_IS_MOCK = False
except ImportError:
    PIPELINE_IS_MOCK = True

    from src.agents.coordination_agent import run_coordination_agent

    _MOCK_LOCATIONS = ["Sector 5, Riverside colony", "Kamla Nagar", "Old Bus Stand area"]
    _MOCK_NEEDS = ["water", "medical supplies", "shelter", "food"]
    _MOCK_URGENCY = ["Low", "Medium", "High", "Critical"]

    def run_pipeline(raw_text: str) -> dict:
        """
        Stand-in for the real Extraction -> Urgency -> Matching ->
        Coordination pipeline. Fakes extraction/urgency/matching with
        light randomness (good enough for UI development and demos),
        then calls the REAL coordination agent so message drafting and
        its fallback behavior can be tested end-to-end.
        """
        need = next((n for n in _MOCK_NEEDS if n in raw_text.lower()), random.choice(_MOCK_NEEDS))
        urgency = random.choice(_MOCK_URGENCY)
        location = random.choice(_MOCK_LOCATIONS)
        quantity = "unspecified quantity"

        matched_resource = {
            "name": "Team Alpha",
            "type": "volunteer",
            "contact": "9876543210",
            "eta_minutes": random.choice([20, 35, 50]),
        } if random.random() > 0.15 else None

        need_data = {
            "need": need,
            "location": location,
            "quantity": quantity,
            "urgency": urgency,
            "matched_resource": matched_resource,
            "citizen_contact": "9123456780",
        }

        coordination_output = run_coordination_agent(need_data)

        status = "pending" if coordination_output.complete else "needs_review"

        return {
            "need": need,
            "location": location,
            "quantity": quantity,
            "urgency": urgency,
            "citizen_contact": need_data["citizen_contact"],
            "matched_resource": matched_resource,
            "coordination": coordination_output.model_dump(),
            "status": status,
        }


def _init_session_state() -> None:
    if "cases" not in st.session_state:
        st.session_state.cases = []


def main() -> None:
    st.set_page_config(
        page_title="Disaster Relief Coordination",
        page_icon="🚨",
        layout="wide",
    )
    inject_base_css()
    _init_session_state()

    st.sidebar.title("🚨 Disaster Relief Agent")
    if PIPELINE_IS_MOCK:
        st.sidebar.warning(
            "Running with a MOCK pipeline (src.controller not found yet). "
            "Extraction/urgency/matching are simulated -- the coordination "
            "agent itself is real.",
            icon="⚠️",
        )

    page = st.sidebar.radio(
        "Navigate",
        options=["Submit a need", "Dashboard", "Review queue"],
    )

    if page == "Submit a need":
        page_submit_need(run_pipeline)
    elif page == "Dashboard":
        page_dashboard()
    elif page == "Review queue":
        page_review_queue()


if __name__ == "__main__":
    main()
