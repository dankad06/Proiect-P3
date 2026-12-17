"""Planificarea turei: depozit -> toate adresele -> înapoi la depozit.

1. fiecare punct (lat, lon) e lipit de cel mai apropiat nod al grafului;
2. se calculează costul A* între toate perechile de puncte (matrice de costuri);
3. ordinea de livrare: nearest neighbor + îmbunătățire 2-opt (costurile sunt asimetrice,
   fiindcă urcarea pe un sens e coborâre pe celălalt, deci se evaluează tot turul);
4. traseul final = A* între punctele consecutive, unite.
"""
from __future__ import annotations

import math

import networkx as nx

from .ascent import ASCENT_THRESHOLD_M, ascent_with_threshold
from .astar import BASE_SPEED_KMH, find_route, make_heuristic
from .cost import DEFAULT_K, make_weight
from .graph_builder import nearest_node


def snap_point(G, lat: float, lon: float, max_snap_m: float = 1500.0):
    """(nod, distanță în metri) pentru cel mai apropiat nod. Eroare dacă punctul e prea departe."""
    proj = G.graph.get("proj")
    if proj is None:
        raise ValueError("Graful nu are proiecție locală (folosiți build_osm_graph).")
    x, y = (float(v) for v in proj.forward(lat, lon))
    node = nearest_node(G, x, y)
    d = math.hypot(G.nodes[node]["x"] - x, G.nodes[node]["y"] - y)
    if d > max_snap_m:
        raise ValueError(f"Punctul (lat={lat}, lon={lon}) e la {d:.0f} m de cea mai apropiată "
                         f"stradă. Verificați coordonatele (ordinea corectă: lat, lon).")
    return node, d


def _normalize(point, default_name: str) -> dict:
    if isinstance(point, dict):
        return {"nume": point.get("nume") or point.get("name") or default_name,
                "lat": float(point["lat"]), "lon": float(point["lon"])}
    lat, lon, *rest = point
    return {"nume": rest[0] if rest else default_name, "lat": float(lat), "lon": float(lon)}


def cost_matrix(G, nodes, weather_factor: float = 1.0, k: float = DEFAULT_K,
                method: str = "astar") -> dict:
    """Costul minim între toate perechile: m[a][b]. method: 'astar' sau 'dijkstra' (mai rapid)."""
    weight = make_weight(weather_factor, k)
    h = make_heuristic(G)
    m = {a: {b: 0.0 for b in nodes} for a in nodes}
    for a in nodes:
        if method == "dijkstra":
            dist = nx.single_source_dijkstra_path_length(G, a, weight=weight)
            for b in nodes:
                m[a][b] = dist.get(b, math.inf)
        else:
            for b in nodes:
                if a != b:
                    try:
                        m[a][b] = nx.astar_path_length(G, a, b, heuristic=h, weight=weight)
                    except nx.NetworkXNoPath:
                        m[a][b] = math.inf
    return m


def _tour_cost(m, tour):
    return sum(m[a][b] for a, b in zip(tour[:-1], tour[1:]))


def _two_opt(m, tour, closed, max_rounds=100):
    best = _tour_cost(m, tour)
    last = len(tour) - 2 if closed else len(tour) - 1
    for _ in range(max_rounds):
        improved = False
        for i in range(1, last):
            for j in range(i + 1, last + 1):
                cand = tour[:i] + tour[i:j + 1][::-1] + tour[j + 1:]
                c = _tour_cost(m, cand)
                if c < best - 1e-9:
                    tour, best, improved = cand, c, True
        if not improved:
            break
    return tour


def order_stops(G, depot, stops, weather_factor: float = 1.0, k: float = DEFAULT_K,
                return_to_depot: bool = True, method: str = "astar", matrix=None) -> list:
    """Ordinea nodurilor: [depot, ..., (depot)]. `stops` = noduri; duplicatele se ignoră."""
    stops = [s for s in dict.fromkeys(stops) if s != depot]
    m = matrix or cost_matrix(G, [depot] + stops, weather_factor, k, method)
    tour, cur, remaining = [depot], depot, list(stops)
    while remaining:
        cur = min(remaining, key=lambda s: m[cur][s])
        tour.append(cur)
        remaining.remove(cur)
    if return_to_depot:
        tour.append(depot)
    return _two_opt(m, tour, closed=return_to_depot) if len(stops) > 1 else tour


def build_full_route(G, tour, weather_factor: float = 1.0, k: float = DEFAULT_K,
                     speed_kmh: float = BASE_SPEED_KMH,
                     ascent_threshold_m: float = ASCENT_THRESHOLD_M) -> dict:
    """Unește rutele A* dintre nodurile consecutive ale turei.

    Urcarea totală se calculează o singură dată, pe profilul de altitudine al întregii ture
    (nu ca sumă a urcărilor pe tronsoane), cu pragul `ascent_threshold_m`.
    """
    legs = [find_route(G, a, b, weather_factor, k, speed_kmh, ascent_threshold_m)
            for a, b in zip(tour[:-1], tour[1:])]
    latlon, coords, profile = [], [], []
    for leg in legs:
        coords.extend(leg["coords"] if not coords else leg["coords"][1:])
        if leg["latlon"]:
            latlon.extend(leg["latlon"] if not latlon else leg["latlon"][1:])
        p = leg["elevations"]
        if not profile:
            profile = list(p)
        else:                                   # profilele din pante pornesc de la 0: le aliniem
            off = profile[-1] - p[0]
            profile.extend(x + off for x in p[1:])
    return {
        "tour": tour, "legs": legs, "coords": coords, "latlon": latlon or None,
        "length_m": sum(l["length_m"] for l in legs),
        "cost": sum(l["cost"] for l in legs),
        "ascent_m": ascent_with_threshold(profile, ascent_threshold_m),
        "elevations": profile,
        "time_min": sum(l["time_min"] for l in legs),
    }


def plan_delivery(G, depot, stops, weather_factor: float = 1.0, k: float = DEFAULT_K,
                  return_to_depot: bool = True, speed_kmh: float = BASE_SPEED_KMH,
                  service_min: float = 2.0, method: str = "astar",
                  max_snap_m: float = 1500.0,
                  ascent_threshold_m: float = ASCENT_THRESHOLD_M) -> dict:
    """Planul complet al turei.

    depot: {"nume", "lat", "lon"} sau (lat, lon); stops: listă de astfel de puncte.
    Returnează un dict cu ordinea livrărilor, distanța, urcarea, durata și traseul (lat, lon).
    """
    if not stops:
        raise ValueError("Lista de adrese e goală.")
    dep = _normalize(depot, "Depozit")
    pts = [_normalize(s, f"Adresa {i}") for i, s in enumerate(stops, 1)]

    depot_node, dep["snap_m"] = snap_point(G, dep["lat"], dep["lon"], max_snap_m)
    by_node: dict = {}
    for p in pts:
        p["node"], p["snap_m"] = snap_point(G, p["lat"], p["lon"], max_snap_m)
        by_node.setdefault(p["node"], []).append(p)

    tour = order_stops(G, depot_node, list(by_node), weather_factor, k, return_to_depot, method)
    full = build_full_route(G, tour, weather_factor, k, speed_kmh, ascent_threshold_m)

    ordine, pos = [], 0

    def add(p, leg):
        nonlocal pos
        pos += 1
        ordine.append({"pozitie": pos, "nume": p["nume"], "lat": p["lat"], "lon": p["lon"],
                       "tronson_m": leg["length_m"] if leg else 0.0,
                       "tronson_min": leg["time_min"] if leg else 0.0})

    for p in by_node.get(depot_node, []):          # adrese chiar la depozit
        add(p, None)
    for i, node in enumerate(tour[1:], 1):
        if i == len(tour) - 1 and return_to_depot:
            break
        for j, p in enumerate(by_node.get(node, [])):
            add(p, full["legs"][i - 1] if j == 0 else None)

    ride_min = full["time_min"]      # include deja vremea (vezi find_route); nu o aplicați din nou
    total_min = ride_min + service_min * len(pts)
    return {
        "depozit": dep,
        "ordine": ordine,
        "se_intoarce_la_depozit": return_to_depot,
        "distanta_m": full["length_m"],
        "distanta_km": full["length_m"] / 1000.0,
        "urcare_m": full["ascent_m"],
        "durata_deplasare_min": ride_min,
        "durata_totala_min": total_min,
        "cost": full["cost"],
        "weather_factor": weather_factor,
        "k": k,
        "coords_latlon": full["latlon"],
        "noduri_tur": tour,
    }
