"""Composite scoring function used to rank candidate resources for a need."""
from src.models.schemas import ExtractedNeed, Resource
from src.utils.constants import URGENCY_WEIGHT
from src.utils.helpers import haversine_km


def score_match(need: ExtractedNeed, resource: Resource, need_lat: float, need_lon: float) -> tuple:
    """
    Returns (score, distance_km). Higher score = better match.
    Weighted combination of:
      - proximity (closer is better)
      - quantity fit (resource should comfortably cover the need, not
        wildly over/under-provision)
      - urgency multiplier (urgent needs favor slightly-farther-but-larger
        resources less strictly; we bias tightly for critical cases)
    """
    distance_km = haversine_km(need_lat, need_lon, resource.lat, resource.lon)
    proximity_score = max(0.0, 1.0 - (distance_km / 100.0))  # 0 at >=100km

    if resource.quantity <= 0:
        quantity_score = 0.0
    else:
        ratio = resource.quantity / max(need.quantity, 1)
        # best when ratio is between 1.0 and 2.0 (enough, with some buffer)
        if ratio < 1.0:
            quantity_score = ratio  # under-provisioned, penalize
        elif ratio <= 2.0:
            quantity_score = 1.0
        else:
            quantity_score = max(0.3, 1.0 - (ratio - 2.0) * 0.1)  # wasteful over-allocation

    urgency_multiplier = 1.0 + (URGENCY_WEIGHT.get(need.urgency, 2) - 1) * 0.05

    score = (0.6 * proximity_score + 0.4 * quantity_score) * urgency_multiplier
    return round(score, 4), round(distance_km, 2)
