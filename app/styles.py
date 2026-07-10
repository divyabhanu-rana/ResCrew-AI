"""
styles.py

Central place for colors, spacing, and CSS used across the Streamlit
frontend. Keeping this separate means pages.py / components.py stay
focused on layout/logic instead of styling.
"""

import streamlit as st

# Urgency color scale -- used consistently across dashboard badges,
# request cards, and the review queue.
URGENCY_COLORS = {
    "Low": "#3B82F6",       # blue
    "Medium": "#F59E0B",    # amber
    "High": "#EF4444",      # red
    "Critical": "#7C2D12",  # dark red / maroon
}

URGENCY_ORDER = ["Critical", "High", "Medium", "Low"]

STATUS_COLORS = {
    "pending": "#94A3B8",       # slate
    "needs_review": "#F59E0B",  # amber
    "approved": "#10B981",      # green
    "dispatched": "#2563EB",    # blue
}

BASE_CSS = """
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.need-card {
    border: 1px solid var(--border-color, #E5E7EB);
    border-radius: 10px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.75rem;
    background-color: var(--secondary-background-color, #FAFAFA);
    color: var(--text-color, #31333F);
}

.need-card h4 {
    margin: 0 0 0.35rem 0;
    color: var(--text-color, #31333F);
}

.urgency-badge {
    display: inline-block;
    padding: 0.15rem 0.6rem;
    border-radius: 999px;
    color: white;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.02em;
}

.status-badge {
    display: inline-block;
    padding: 0.15rem 0.6rem;
    border-radius: 999px;
    color: white;
    font-size: 0.7rem;
    font-weight: 600;
    margin-left: 0.4rem;
}

.message-box {
    border-left: 3px solid var(--primary-color, #CBD5E1);
    padding: 0.6rem 0.9rem;
    background-color: var(--secondary-background-color, #F8FAFC);
    color: var(--text-color, #31333F);
    border-radius: 6px;
    margin-bottom: 0.6rem;
    font-size: 0.92rem;
}

.message-box strong {
    display: block;
    margin-bottom: 0.2rem;
    font-size: 0.8rem;
    color: var(--text-color, #475569);
    opacity: 0.75;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.missing-fields {
    color: #B91C1C;
    font-size: 0.85rem;
    font-weight: 500;
}
</style>
"""


def inject_base_css() -> None:
    """Call once near the top of app.py."""
    st.markdown(BASE_CSS, unsafe_allow_html=True)


def urgency_badge_html(urgency: str) -> str:
    color = URGENCY_COLORS.get(urgency, "#6B7280")
    return f'<span class="urgency-badge" style="background-color:{color}">{urgency}</span>'


def status_badge_html(status: str) -> str:
    color = STATUS_COLORS.get(status, "#6B7280")
    label = status.replace("_", " ").title()
    return f'<span class="status-badge" style="background-color:{color}">{label}</span>'
