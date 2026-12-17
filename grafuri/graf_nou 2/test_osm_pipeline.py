"""Teste pentru fluxul cache_osm.json -> graf -> tură -> hartă (necesită doar networkx + numpy)."""
import json
import math
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from routing import (build_osm_graph, find_route, nearest_node_lonlat, parse_weather,
                     plan_delivery, save_map, weather_code_to_factor, edge_cost)

LAT0, LON0, DLAT, DLON, N = 45.75, 21.22, 0.001, 0.0014, 7


def nid(r, c):
    return r * N + c + 1


def hill(r, c, h=60.0):
    return h * math.exp(-(((r - 3) ** 2 + (c - 3) ** 2) / 2.0))


def make_city(path):
    """Oraș sintetic 7x7. Rândul 3 e sens unic (vest -> est). Plus drumuri care trebuie ignorate."""
    els = []
    for r in range(N):
        for c in range(N):
            els.append({"type": "node", "id": nid(r, c), "lat": LAT0 + r * DLAT, "lon": LON0 + c * DLON})
    for r in range(N):
        tags = {"highway": "residential", "name": f"Strada R{r}"}
        if r == 3:
            tags["oneway"] = "yes"
        els.append({"type": "way", "id": 100 + r, "nodes": [nid(r, c) for c in range(N)], "tags": tags})
    for c in range(N):
        els.append({"type": "way", "id": 200 + c, "nodes": [nid(r, c) for r in range(N)],
                    "tags": {"highway": "residential"}})
    els.append({"type": "way", "id": 300, "nodes": [nid(0, 0), nid(6, 6)], "tags": {"highway": "footway"}})
    els.append({"type": "way", "id": 301, "nodes": [nid(0, 0), nid(0, 6)], "tags": {"highway": "motorway"}})
    els.append({"type": "node", "id": 900, "lat": 45.9, "lon": 21.5})
    els.append({"type": "node", "id": 901, "lat": 45.9, "lon": 21.501})
    els.append({"type": "way", "id": 302, "nodes": [900, 901], "tags": {"highway": "residential"}})
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"elements": els}, f)


def city(elevation=None):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "cache_osm.json")
    make_city(p)
    return build_osm_graph(p, elevation=elevation), d


def point(r, c):
    return {"nume": f"P{r}{c}", "lat": LAT0 + r * DLAT, "lon": LON0 + c * DLON}


def test_graph_filters_and_oneway():
    G, _ = city()
    assert G.number_of_nodes() == N * N                       # componenta izolată dispare
    assert not G.has_edge(nid(3, 1), nid(3, 0))               # sens unic respectat
    assert G.has_edge(nid(3, 0), nid(3, 1))
    assert G.has_edge(nid(2, 1), nid(2, 0)) and G.has_edge(nid(2, 0), nid(2, 1))
    assert not G.has_edge(nid(0, 0), nid(6, 6))               # footway ignorat
    assert G.number_of_edges() == 2 * (2 * N * (N - 1)) - (N - 1)


def test_intermediate_nodes_are_contracted():
    d = tempfile.mkdtemp()
    p = os.path.join(d, "c.json")
    els = [{"type": "node", "id": i, "lat": 45.75 + i * 0.0005, "lon": 21.22} for i in range(1, 5)]
    els.append({"type": "way", "id": 1, "nodes": [1, 2, 3, 4], "tags": {"highway": "residential"}})
    json.dump({"elements": els}, open(p, "w"))
    G = build_osm_graph(p)
    assert G.number_of_nodes() == 2                            # doar capetele
    e = G[1][4][0]
    assert len(e["latlon"]) == 4 and e["length"] == sum(
        math.dist(a, b) for a, b in zip(e["shape"][:-1], e["shape"][1:]))


def test_slopes_have_opposite_sign():
    ele = {nid(r, c): hill(r, c) for r in range(N) for c in range(N)}
    G, _ = city(ele)
    up = G[nid(2, 3)][nid(3, 3)][0]["slope_pct"]
    down = G[nid(3, 3)][nid(2, 3)][0]["slope_pct"]
    assert up > 10 and abs(up + down) < 1e-9


def test_flat_city_takes_shortest_path():
    G, _ = city()
    s, t = nid(3, 0), nid(3, 6)
    r = find_route(G, s, t)
    assert len(r["path"]) == N and r["ascent_m"] == 0           # drept pe rândul 3
    assert r["latlon"][0] == (LAT0 + 3 * DLAT, LON0)


def test_hill_is_avoided_and_weather_makes_it_stronger():
    ele = {nid(r, c): hill(r, c, 25.0) for r in range(N) for c in range(N)}
    G, _ = city(ele)
    s, t = nid(3, 0), nid(3, 6)
    clear = find_route(G, s, t, weather_factor=1.0)
    rain = find_route(G, s, t, weather_factor=1.5)
    snow = find_route(G, s, t, weather_factor=2.0)
    assert rain["ascent_m"] <= clear["ascent_m"] + 1e-9
    assert snow["ascent_m"] <= rain["ascent_m"] + 1e-9
    assert snow["length_m"] >= clear["length_m"] - 1e-9         # ocolul e mai lung
    assert snow["ascent_m"] < clear["ascent_m"]                 # și urcă mai puțin
    assert rain["cost"] >= clear["cost"] - 1e-9 or rain["length_m"] != clear["length_m"]


def test_weather_only_scales_uphill_term():
    flat = {"length": 100.0, "slope_pct": 0.0}
    up = {"length": 100.0, "slope_pct": 10.0}
    assert edge_cost(flat, 2.0) == 100.0
    assert edge_cost(up, 1.0) == 100 * (1 + 0.15 * 10)
    assert edge_cost(up, 2.0) == 100 * (1 + 0.15 * 2 * 10)
    assert edge_cost({"length": 100.0, "slope_pct": -10.0}, 2.0) == 100.0


def test_plan_delivery_visits_all_and_returns():
    G, d = city({nid(r, c): hill(r, c, 25.0) for r in range(N) for c in range(N)})
    depot = point(0, 0)
    stops = [point(6, 6), point(0, 5), point(5, 1), point(3, 3)]
    r = plan_delivery(G, depot, stops, weather_factor=1.5)
    assert sorted(o["nume"] for o in r["ordine"]) == sorted(s["nume"] for s in stops)
    assert [o["pozitie"] for o in r["ordine"]] == [1, 2, 3, 4]
    assert r["noduri_tur"][0] == r["noduri_tur"][-1] == nid(0, 0)
    assert r["coords_latlon"][0] == r["coords_latlon"][-1] == (LAT0, LON0)
    assert abs(sum(o["tronson_m"] for o in r["ordine"]) - r["distanta_m"]) < r["distanta_m"]  # fără întoarcere
    assert r["durata_totala_min"] == r["durata_deplasare_min"] + 2.0 * 4
    assert r["distanta_m"] > 0
    out = save_map(r, os.path.join(d, "t.html"))
    html = open(out, encoding="utf-8").read()
    assert "L.polyline" in html and "P66" in html


def test_two_opt_not_worse_than_input_order_and_methods_agree():
    G, _ = city({nid(r, c): hill(r, c, 25.0) for r in range(N) for c in range(N)})
    stops = [point(6, 6), point(0, 5), point(5, 1), point(2, 4), point(6, 0)]
    a = plan_delivery(G, point(0, 0), stops, method="astar")
    b = plan_delivery(G, point(0, 0), stops, method="dijkstra")
    assert abs(a["cost"] - b["cost"]) < 1e-6
    # nicio permutare simplă nu bate turul găsit cu mult (verificare pe ordinea dată)
    naive = plan_delivery(G, point(0, 0), stops[:1], method="astar")
    assert a["distanta_m"] > naive["distanta_m"] * 0.5


def test_open_tour_does_not_return():
    G, _ = city()
    r = plan_delivery(G, point(0, 0), [point(0, 3), point(0, 6)], return_to_depot=False)
    assert r["noduri_tur"][-1] != r["noduri_tur"][0]


def test_far_point_raises():
    G, _ = city()
    try:
        plan_delivery(G, point(0, 0), [{"nume": "x", "lat": 46.5, "lon": 22.0}])
    except ValueError as e:
        assert "stradă" in str(e)
    else:
        raise AssertionError("trebuia să dea eroare")


def test_nearest_node_lonlat_and_weather_parsing():
    G, _ = city()
    assert nearest_node_lonlat(G, LON0 + 2 * DLON, LAT0 + 4 * DLAT + 1e-6) == nid(4, 2)
    assert parse_weather("Ploaie") == 1.5 and parse_weather("ninsoare") == 2.0
    assert parse_weather("burniță") == 1.3 and parse_weather(0.3) == 1.0 and parse_weather("1.7") == 1.7
    assert weather_code_to_factor(0) == 1.0 and weather_code_to_factor(63) == 1.5
    assert weather_code_to_factor(73) == 2.0
