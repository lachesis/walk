import networkx as nx

from walk.poi import POI, _haversine
from walk.report import format_csv, format_json, format_table
from walk.scoring import WalkabilityResult, score_location


def test_haversine():
    d = _haversine(47.6062, -122.3321, 47.6092, -122.3321)
    assert 0.2 < d < 0.3


def test_scoring_no_pois():
    G = nx.MultiDiGraph()
    result = score_location(
        "123 Test St", 47.6062, -122.3321, [], G, radius_miles=2.0
    )
    assert result.score == 0
    assert len(result.details) == 6


def test_scoring_one_category(monkeypatch):
    G = nx.MultiDiGraph()
    G.graph["crs"] = "EPSG:4326"
    G.add_node(1, x=-122.3321, y=47.6062)
    G.add_node(2, x=-122.3300, y=47.6080)
    G.add_edge(1, 2, length=100)
    G.add_edge(2, 1, length=100)

    def mock_walking(*args, **kwargs):
        return (0.3, 6.0)

    monkeypatch.setattr("walk.scoring.walking_distance", mock_walking)

    pois = [
        POI(name="Safeway", category="Grocery", lat=47.6080, lon=-122.3300, tags={}),
    ]
    result = score_location(
        "123 Test St", 47.6062, -122.3321, pois, G, radius_miles=2.0
    )
    assert result.score == 1
    assert result.details[0].category == "Grocery"


def test_format_table():
    r = WalkabilityResult(
        address="123 Test St",
        lat=47.6062,
        lon=-122.3321,
        score=3,
        details=[],
    )
    out = format_table(r)
    assert "123 Test St" in out
    assert "3/6" in out


def test_format_json():
    r = WalkabilityResult(
        address="123 Test St",
        lat=47.6062,
        lon=-122.3321,
        score=3,
        details=[],
    )
    out = format_json([r])
    assert "123 Test St" in out
    assert "score" in out


def test_format_csv():
    r = WalkabilityResult(
        address="123 Test St",
        lat=47.6062,
        lon=-122.3321,
        score=3,
        details=[],
    )
    out = format_csv([r])
    assert "123 Test St" in out
    assert "Address" in out
