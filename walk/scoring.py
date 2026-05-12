from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import networkx as nx

from walk.poi import POI, filter_pois_by_distance
from walk.route import walking_distance


@dataclass
class POIResult:
    category: str
    name: str
    line_dist_mi: float
    walk_dist_mi: Optional[float]
    walk_time_min: Optional[float]


@dataclass
class WalkabilityResult:
    address: str
    lat: float
    lon: float
    score: int
    max_score: int = 6
    details: list[POIResult] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


CATEGORIES = ["Grocery", "Coffee", "Restaurant", "Bar", "Post Office", "Library"]


def score_location(
    address: str,
    lat: float,
    lon: float,
    pois: list[POI],
    street_network: nx.MultiDiGraph,
    radius_miles: float = 2.0,
) -> WalkabilityResult:
    nearby = filter_pois_by_distance(pois, lat, lon, radius_miles)
    nearby_by_cat: dict[str, list[tuple[POI, float]]] = {c: [] for c in CATEGORIES}
    for poi, dist in nearby:
        nearby_by_cat[poi.category].append((poi, dist))

    details: list[POIResult] = []
    found = 0

    for cat in CATEGORIES:
        candidates = nearby_by_cat[cat]
        if not candidates:
            details.append(
                POIResult(
                    category=cat,
                    name="—",
                    line_dist_mi=float("inf"),
                    walk_dist_mi=None,
                    walk_time_min=None,
                )
            )
            continue

        best_poi, best_line_dist = min(candidates, key=lambda x: x[1])
        walk_mi, walk_min = walking_distance(
            street_network, (lat, lon), (best_poi.lat, best_poi.lon)
        )

        if walk_mi <= radius_miles:
            found += 1

        details.append(
            POIResult(
                category=cat,
                name=best_poi.name,
                line_dist_mi=round(best_line_dist, 2),
                walk_dist_mi=round(walk_mi, 2),
                walk_time_min=round(walk_min, 1),
            )
        )

    details.sort(key=lambda r: r.walk_dist_mi if r.walk_dist_mi is not None else float("inf"))

    return WalkabilityResult(
        address=address,
        lat=lat,
        lon=lon,
        score=found,
        details=details,
    )
