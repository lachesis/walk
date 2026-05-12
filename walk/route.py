from __future__ import annotations

from pathlib import Path
from typing import Optional

import networkx as nx
import osmnx as ox

from walk.poi import _haversine

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"
NETWORK_CACHE = CACHE_DIR / "network.graphml"
WALK_SPEED_MPH = 3.0


def get_network(bbox: tuple[float, float, float, float]) -> nx.MultiDiGraph:
    south, west, north, east = bbox
    G = ox.graph_from_bbox(
        (west, south, east, north), network_type="walk", simplify=True
    )
    return G


def get_network_cached(
    bbox: tuple[float, float, float, float], use_cache: bool = True
) -> nx.MultiDiGraph:
    if use_cache and NETWORK_CACHE.exists():
        G = ox.load_graphml(NETWORK_CACHE)
        cached_bbox = G.graph.get("cached_bbox")
        if cached_bbox is not None and tuple(cached_bbox) == bbox:
            return G
        NETWORK_CACHE.unlink()

    G = get_network(bbox)
    G.graph["cached_bbox"] = bbox

    if use_cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        ox.save_graphml(G, NETWORK_CACHE)

    return G


def _nearest_node(G: nx.MultiDiGraph, lat: float, lon: float) -> Optional[int]:
    return ox.distance.nearest_nodes(G, lon, lat)


def walking_distance(
    G: nx.MultiDiGraph,
    origin: tuple[float, float],
    dest: tuple[float, float],
) -> tuple[float, float]:
    orig_node = _nearest_node(G, origin[0], origin[1])
    dest_node = _nearest_node(G, dest[0], dest[1])

    if orig_node is None or dest_node is None:
        return _fallback_distance(origin, dest)

    try:
        path_len = nx.shortest_path_length(G, orig_node, dest_node, weight="length")
        miles = path_len * 0.000621371
        minutes = miles / WALK_SPEED_MPH * 60
        return (miles, minutes)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return _fallback_distance(origin, dest)


def _fallback_distance(
    origin: tuple[float, float], dest: tuple[float, float]
) -> tuple[float, float]:
    straight = _haversine(origin[0], origin[1], dest[0], dest[1])
    miles = straight * 1.3
    minutes = miles / WALK_SPEED_MPH * 60
    return (miles, minutes)
