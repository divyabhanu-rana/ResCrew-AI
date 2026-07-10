"""Unit tests for the deterministic matching/scoring engine."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models.schemas import ExtractedNeed, Resource
from src.matching.scoring import score_match
from src.matching.filters import filter_resources


def make_need(**kwargs):
    defaults = dict(need_type="water", quantity=40, location="Mandi", urgency="high",
                     summary="test", confidence=0.9)
    defaults.update(kwargs)
    return ExtractedNeed(**defaults)


def make_resource(**kwargs):
    defaults = dict(resource_id="R1", type="water", quantity=100, location="Mandi",
                     lat=31.7084, lon=76.9319, status="available")
    defaults.update(kwargs)
    return Resource(**defaults)


def test_score_prefers_closer_resource():
    need = make_need()
    close = make_resource(resource_id="close", lat=31.71, lon=76.93)
    far = make_resource(resource_id="far", lat=32.90, lon=78.20)
    s_close, _ = score_match(need, close, 31.7084, 76.9319)
    s_far, _ = score_match(need, far, 31.7084, 76.9319)
    assert s_close > s_far


def test_score_penalizes_under_provisioning():
    need = make_need(quantity=100)
    small = make_resource(quantity=10)
    big = make_resource(quantity=150)
    s_small, _ = score_match(need, small, 31.7084, 76.9319)
    s_big, _ = score_match(need, big, 31.7084, 76.9319)
    assert s_big > s_small


def test_filter_excludes_wrong_type_and_unavailable():
    need = make_need(need_type="water")
    resources = [
        make_resource(resource_id="ok", type="water", status="available"),
        make_resource(resource_id="wrong_type", type="food", status="available"),
        make_resource(resource_id="unavailable", type="water", status="dispatched"),
    ]
    filtered = filter_resources(need, resources, 31.7084, 76.9319)
    ids = [r.resource_id for r in filtered]
    assert "ok" in ids
    assert "wrong_type" not in ids
    assert "unavailable" not in ids


def test_filter_excludes_out_of_radius():
    need = make_need(need_type="water")
    far_resource = make_resource(resource_id="far", lat=40.0, lon=90.0)
    filtered = filter_resources(need, [far_resource], 31.7084, 76.9319, radius_km=50)
    assert filtered == []
