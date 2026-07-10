"""
Top-level matching / retrieval function: filter -> score -> rank.
This is the 'memory / retrieval' layer for resources: it treats the
resources table as a searchable store and retrieves the best-fit subset
for a given need.
"""
from typing import List

from src import config
from src.models.schemas import ExtractedNeed, MatchCandidate, Resource
from src.matching.filters import filter_resources
from src.matching.scoring import score_match
from src.tools.executor import geocode_location


def find_matches(need: ExtractedNeed, resources: List[Resource], top_n: int = config.TOP_N_MATCHES):
    geo = geocode_location(need.location)
    need_lat, need_lon = geo["lat"], geo["lon"]

    filtered = filter_resources(need, resources, need_lat, need_lon)
    scored = []
    for r in filtered:
        score, dist = score_match(need, r, need_lat, need_lon)
        scored.append(MatchCandidate(resource=r, distance_km=dist, score=score))

    scored.sort(key=lambda c: c.score, reverse=True)
    return scored[:top_n], (need_lat, need_lon)
