from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import requests

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_TIMEOUT = 180
WALK_SPEED_MPH = 3.0

CATEGORY_TAGS = {
    "Grocery": [
        ('shop', 'supermarket'),
        ('shop', 'convenience'),
        ('shop', 'grocery'),
    ],
    "Coffee": [
        ('amenity', 'cafe'),
    ],
    "Restaurant": [
        ('amenity', 'restaurant'),
        ('amenity', 'fast_food'),
    ],
    "Bar": [
        ('amenity', 'bar'),
        ('amenity', 'pub'),
    ],
    "Post Office": [
        ('amenity', 'post_office'),
    ],
    "Library": [
        ('amenity', 'library'),
    ],
}


@dataclass
class POI:
    name: str
    category: str
    lat: float
    lon: float
    tags: dict


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 3958.8
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _build_overpass_query(south: float, west: float, north: float, east: float) -> str:
    clauses = []
    for _category, tag_pairs in CATEGORY_TAGS.items():
        for k, v in tag_pairs:
            clauses.append(f'  node["{k}"="{v}"]({south},{west},{north},{east});')
            clauses.append(f'  way["{k}"="{v}"]({south},{west},{north},{east});')
    return f"""
[out:json][timeout:180];
(
{chr(10).join(clauses)}
);
out center;
""".strip()


def find_pois_bbox(
    south: float, west: float, north: float, east: float
) -> list[POI]:
    query = _build_overpass_query(south, west, north, east)
    headers = {"Accept": "application/json", "User-Agent": "walk/0.1.0"}
    resp = None
    for attempt in range(3):
        resp = requests.post(
            OVERPASS_URL,
            data={"data": query},
            headers=headers,
            timeout=OVERPASS_TIMEOUT,
        )
        if resp.status_code == 504 and attempt < 2:
            import time
            time.sleep(5)
            continue
        resp.raise_for_status()
        break
    resp.raise_for_status()
    data = resp.json()

    pois: list[POI] = []
    for element in data.get("elements", []):
        tags = element.get("tags", {})
        lat = element.get("lat") or element.get("center", {}).get("lat")
        lon = element.get("lon") or element.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue

        category = _categorize(tags)
        if category is None:
            continue

        name = tags.get("name", f"Unnamed {_categorize(tags)}")
        pois.append(POI(name=name, category=category, lat=lat, lon=lon, tags=tags))

    return pois


def _categorize(tags: dict) -> Optional[str]:
    for category, tag_pairs in CATEGORY_TAGS.items():
        for k, v in tag_pairs:
            if tags.get(k) == v:
                return category
    return None


def filter_pois_by_distance(
    pois: list[POI], lat: float, lon: float, radius_miles: float
) -> list[tuple[POI, float]]:
    results: list[tuple[POI, float]] = []
    for poi in pois:
        dist = _haversine(lat, lon, poi.lat, poi.lon)
        if dist <= radius_miles:
            results.append((poi, dist))
    return results
