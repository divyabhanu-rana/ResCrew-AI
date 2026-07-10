"""
components.py

Reusable, stateless render functions used by pages.py. Each function
renders a self-contained piece of UI given plain data (dicts) -- no
session_state reads/writes happen in here, so these stay easy to test
and reuse across pages.

Expected shape of a "case" dict (produced by the pipeline / mock pipeline
in app.py):

{
    "id": "case-0001",
    "need": "water",
    "location": "Sector 5, Riverside colony",
    "quantity": "20 people",
    "urgency": "High",                      # Low / Medium / High / Critical
    "citizen_contact": "9123456780",
    "matched_resource": {...} | None,
    "coordination": {
        "complete": bool,
        "missing_fields": [str, ...],
        "volunteer_message": str | None,
        "ngo_message": str | None,
        "citizen_message": str | None,
    } | None,
    "status": "pending" | "needs_review" | "approved" | "dispatched",
}
"""

import streamlit as st

from app.styles import status_badge_html, urgency_badge_html


def render_need_card(case: dict) -> None:
    """Compact summary card for a single case -- used on the dashboard."""
    resource = case.get("matched_resource")
    resource_line = (
        f"Matched: {resource.get('name')} ({resource.get('type')}, "
        f"ETA {resource.get('eta_minutes')} min)"
        if resource
        else "No resource matched yet"
    )

    st.markdown(
        f"""
        <div class="need-card">
            <h4>{case.get("need", "Unknown need").title()} &mdash; {case.get("location", "Unknown location")}
                {urgency_badge_html(case.get("urgency", "Low"))}
                {status_badge_html(case.get("status", "pending"))}
            </h4>
            <div>Quantity: {case.get("quantity", "N/A")}</div>
            <div>{resource_line}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_coordination_messages(coordination: dict) -> None:
    """Renders the three drafted messages plus a missing-fields warning."""
    if not coordination:
        st.info("Coordination messages not generated yet.")
        return

    if not coordination.get("complete", True):
        missing = coordination.get("missing_fields") or []
        if missing:
            st.markdown(
                f'<div class="missing-fields">⚠ Missing fields: {", ".join(missing)}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="missing-fields">⚠ Marked incomplete by the coordination agent.</div>',
                unsafe_allow_html=True,
            )

    _render_message_box("Volunteer message", coordination.get("volunteer_message"))
    _render_message_box("NGO message", coordination.get("ngo_message"))
    _render_message_box("Citizen message", coordination.get("citizen_message"))


def _render_message_box(label: str, message: str | None) -> None:
    text = message if message else "(not generated)"
    st.markdown(
        f"""
        <div class="message-box">
            <strong>{label}</strong>{text}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_approval_controls(case: dict, on_approve, on_reject) -> None:
    """
    Renders Approve / Reject buttons for a case in the review queue.
    on_approve / on_reject are callables taking the case id, wired up by
    the calling page (pages.py) so this component stays free of
    session_state logic.
    """
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Approve & Dispatch", key=f"approve_{case['id']}"):
            on_approve(case["id"])
    with col2:
        if st.button("🚩 Reject / Escalate", key=f"reject_{case['id']}"):
            on_reject(case["id"])


def render_editable_messages(case: dict) -> dict:
    """
    Lets a human reviewer tweak the drafted messages before dispatch.
    Returns a dict of the (possibly edited) message text, keyed the same
    way as CoordinationOutput, for the calling page to save back.
    """
    coordination = case.get("coordination") or {}
    edited = {}
    edited["volunteer_message"] = st.text_area(
        "Volunteer message",
        value=coordination.get("volunteer_message") or "",
        key=f"edit_volunteer_{case['id']}",
    )
    edited["ngo_message"] = st.text_area(
        "NGO message",
        value=coordination.get("ngo_message") or "",
        key=f"edit_ngo_{case['id']}",
    )
    edited["citizen_message"] = st.text_area(
        "Citizen message",
        value=coordination.get("citizen_message") or "",
        key=f"edit_citizen_{case['id']}",
    )
    return edited


def render_summary_metrics(cases: list[dict]) -> None:
    """Top-of-dashboard metric row: counts by status."""
    total = len(cases)
    pending = sum(1 for c in cases if c.get("status") == "pending")
    needs_review = sum(1 for c in cases if c.get("status") == "needs_review")
    dispatched = sum(1 for c in cases if c.get("status") == "dispatched")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total requests", total)
    col2.metric("Pending", pending)
    col3.metric("Needs review", needs_review)
    col4.metric("Dispatched", dispatched)
