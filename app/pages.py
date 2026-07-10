"""
pages.py

The three screens of the app:

1. page_submit_need   -- citizen/volunteer submits a raw report; runs it
                          through the pipeline (or mock pipeline).
2. page_dashboard      -- overview of all cases so far, filterable by
                          urgency/status.
3. page_review_queue   -- human-in-the-loop screen: review + edit the
                          drafted messages, then approve or reject.

All pages read/write `st.session_state.cases`, a list of case dicts (see
components.py docstring for the shape). Session state is initialized in
main.py so these functions can assume it already exists.
"""

import uuid

import streamlit as st

from app.components import (
    render_approval_controls,
    render_coordination_messages,
    render_editable_messages,
    render_need_card,
    render_summary_metrics,
)
from app.styles import URGENCY_ORDER


def page_submit_need(run_pipeline) -> None:
    """
    `run_pipeline` is injected from main.py -- either the real pipeline
    (src.controller.run_pipeline) or the mock fallback, depending on
    whether the rest of the team's agents are wired up yet.
    """
    st.subheader("Report a need")
    st.caption(
        "Describe what's needed in plain language, as a citizen or "
        "volunteer would. The pipeline will extract structured details, "
        "assess urgency, match a resource, and draft coordination messages."
    )

    with st.form("submit_need_form", clear_on_submit=True):
        raw_text = st.text_area(
            "Report",
            placeholder=(
                "e.g. Need drinking water urgently for about 20 people "
                "near the Riverside colony, Sector 5. My number is "
                "9123456780."
            ),
            height=120,
        )
        submitted = st.form_submit_button("Submit report")

    if submitted:
        if not raw_text.strip():
            st.warning("Please describe the need before submitting.")
            return

        with st.spinner("Running through extraction, matching, and coordination..."):
            case = run_pipeline(raw_text)

        case["id"] = case.get("id") or f"case-{uuid.uuid4().hex[:8]}"
        st.session_state.cases.insert(0, case)
        st.success(f"Report processed — urgency: {case.get('urgency', 'Unknown')}.")
        render_need_card(case)
        render_coordination_messages(case.get("coordination"))


def page_dashboard() -> None:
    st.subheader("Dashboard")
    cases = st.session_state.cases

    if not cases:
        st.info("No requests submitted yet. Use 'Submit a need' to add one.")
        return

    render_summary_metrics(cases)
    st.divider()

    col_filter, _ = st.columns([1, 3])
    with col_filter:
        urgency_filter = st.multiselect(
            "Filter by urgency", options=URGENCY_ORDER, default=URGENCY_ORDER
        )

    filtered = [c for c in cases if c.get("urgency", "Low") in urgency_filter]

    if not filtered:
        st.info("No requests match the selected filters.")
        return

    for case in filtered:
        render_need_card(case)
        with st.expander("View drafted messages"):
            render_coordination_messages(case.get("coordination"))


def page_review_queue() -> None:
    st.subheader("Review queue")
    st.caption(
        "Cases the coordination agent flagged as incomplete, or that "
        "used the templated fallback (LLM unavailable), land here for a "
        "human to review before dispatch."
    )

    cases = st.session_state.cases
    review_cases = [
        c
        for c in cases
        if c.get("status") in ("pending", "needs_review")
    ]

    if not review_cases:
        st.success("Nothing waiting for review right now.")
        return

    for case in review_cases:
        with st.container(border=True):
            render_need_card(case)
            edited = render_editable_messages(case)

            render_approval_controls(
                case,
                on_approve=lambda case_id, edited=edited: _approve_case(case_id, edited),
                on_reject=_reject_case,
            )


def _approve_case(case_id: str, edited_messages: dict) -> None:
    for case in st.session_state.cases:
        if case["id"] == case_id:
            case.setdefault("coordination", {})
            case["coordination"].update(edited_messages)
            case["status"] = "dispatched"
            break
    st.rerun()


def _reject_case(case_id: str) -> None:
    for case in st.session_state.cases:
        if case["id"] == case_id:
            case["status"] = "needs_review"
            break
    st.rerun()
