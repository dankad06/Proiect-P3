import math
import sys
from pathlib import Path

import geopandas as gpd
import networkx as nx
import pytest
from shapely.geometry import LineString

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from routing import (RouteNotFound, build_graph, cost_matrix, edge_cost, find_route,
                     nearest_node, order_stops, build_full_route, weather_code_to_factor)
from routing.astar import make_heuristic
from routing.cost import make_weight

# Triunghi: 1 (0,0) --- 2 (1000,0) direct = urcare 10%; ocolul prin 3 (500,500) e plat.
P = {1: (0, 0), 2: (1000, 0), 3: (500, 500), 4: (5000, 5000)}


def line(a, b):
    return LineString([P[a], P[b]])


@pytest.fixture()
def G():
    rows = [
        {"u": 1, "v": 2, "geom": line(1, 2), "length_m": 1000.0, "slope_pct": 10.0, "highway": "residential"},
        {"u": 1, "v": 3, "geom": line(1, 3), "length_m": None, "slope_pct": 0.0, "highway": "cycleway"},
        {"u": 3, "v": 2, "geom": line(3, 2), "length_m": None, "slope_pct": 0.0, "highway": "cycleway"},
    ]
    gdf = gpd.GeoDataFrame(rows, geometry="geom", crs="EPSG:3844")
    graph = build_graph(gdf)
    graph.add_node(4, x=5000, y=5000)  # nod izolat
    return graph


def test_graph_is_bidirectional_with_opposite_slope(G):
    assert G[1][2][0]["slope_pct"] == 10.0
    assert G[2][1][0]["slope_pct"] == -10.0
    assert G.number_of_edges() == 6


def test_avoids_steep_uphill(G):
    r = find_route(G, 1, 2)
    assert r["path"] == [1, 3, 2]              # ocolul plat
    assert r["length_m"] == pytest.approx(2 * math.hypot(500, 500))


def test_takes_direct_when_downhill(G):
    r = find_route(G, 2, 1)
    assert r["path"] == [2, 1]
    assert r["cost"] == pytest.approx(1000.0)   # coborârea nu penalizează
    assert r["ascent_m"] == 0


def test_weather_changes_choice_on_mild_slope():
    # panta de doar 2%: pe vreme bună direct e mai ieftin, pe ploaie puternică ocolul plat câștigă
    rows = [
        {"u": 1, "v": 2, "geom": line(1, 2), "length_m": 1000.0, "slope_pct": 2.0, "highway": "r"},
        {"u": 1, "v": 3, "geom": line(1, 3), "length_m": None, "slope_pct": 0.0, "highway": "r"},
        {"u": 3, "v": 2, "geom": line(3, 2), "length_m": None, "slope_pct": 0.0, "highway": "r"},
    ]
    g = build_graph(gpd.GeoDataFrame(rows, geometry="geom", crs="EPSG:3844"))
    assert find_route(g, 1, 2, weather_factor=1.0)["path"] == [1, 2]
    assert find_route(g, 1, 2, weather_factor=2.0)["path"] == [1, 3, 2]


def test_weather_factor_below_one_is_clamped():
    assert edge_cost({"length": 100, "slope_pct": 0}, 0.5) == 100


def test_heuristic_is_admissible(G):
    h = make_heuristic(G)
    w = make_weight(1.3)
    for s in (1, 2, 3):
        dist = nx.single_source_dijkstra_path_length(G, s, weight=w)
        for t, true_cost in dist.items():
            assert h(s, t) <= true_cost + 1e-9


def test_no_route_raises(G):
    with pytest.raises(RouteNotFound):
        find_route(G, 1, 4)


def test_nearest_node(G):
    assert nearest_node(G, 10, 10) == 1
    assert nearest_node(G, 990, -20) == 2


def test_coords_follow_geometry(G):
    r = find_route(G, 1, 2)
    assert r["coords"][0] == (0, 0) and r["coords"][-1] == (1000, 0)
    assert (500, 500) in r["coords"]


def test_multistop_order_and_full_route(G):
    order = order_stops(G, 1, [2, 3])
    assert order[0] == 1 and order[-1] == 1 and set(order) == {1, 2, 3}
    m = cost_matrix(G, [1, 2, 3])
    assert m[1][1] == 0
    full = build_full_route(G, order)
    assert full["length_m"] > 0 and len(full["legs"]) == 3


def test_weather_codes():
    assert weather_code_to_factor(0) == 1.0
    assert weather_code_to_factor(63) == 1.5
    assert weather_code_to_factor(73) == 2.0
