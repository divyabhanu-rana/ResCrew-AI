"""Deterministic hard filters applied before scoring (the 'retrieval' step)."""
from typing import List

from src import config
from src.models.schemas import ExtractedNeed, Resource
from src.utils.helpers import haversine_km


def filter_resources(
    need: ExtractedNeed,
    resources: List[Resource],
    need_lat: float,
    need_lon: float,
    radius_km: float = config.MATCH_RADIUS_KM,
) -> List[Resource]:
    """Keep only available resources of the right type within radius_km."""
    out = []
    for r in resources:
        if r.status != "available":
            continue
        if r.type != need.need_type:
            continue
        dist = haversine_km(need_lat, need_lon, r.lat, r.lon)
        if dist <= radius_km:
            out.append(r)
    return out
