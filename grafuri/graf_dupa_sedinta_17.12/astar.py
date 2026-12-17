"""Căutarea rutei cu A* și formatarea rezultatului."""
from __future__ import annotations

import math

import networkx as nx

from .ascent import ASCENT_THRESHOLD_M, ascent_with_threshold
from .cost import DEFAULT_K, edge_cost, make_weight

BASE_SPEED_KMH = 15.0   # viteza medie cu bicicleta


class RouteNotFound(Exception):
    """Nu există drum între cele două noduri."""


def make_heuristic(G: nx.MultiDiGraph):
    """Distanța euclidiană în linie dreaptă (metri) - admisibilă, fiindcă cost >= lungime."""
    def h(a, b):
        return math.hypot(G.nodes[a]["x"] - G.nodes[b]["x"], G.nodes[a]["y"] - G.nodes[b]["y"])
    return h


def _edge_shape(G, a, b, e):
    if e.get("geometry") is not None:
        return list(e["geometry"].coords)
    if e.get("shape"):
        return list(e["shape"])
    return [(G.nodes[a]["x"], G.nodes[a]["y"]), (G.nodes[b]["x"], G.nodes[b]["y"])]


def _edge_latlon(G, a, b, e):
    if e.get("latlon"):
        return list(e["latlon"])
    na, nb = G.nodes[a], G.nodes[b]
    if "lat" in na and "lat" in nb:
        return [(na["lat"], na["lon"]), (nb["lat"], nb["lon"])]
    return None


def _elevation_profile(G, path, edges):
    """Altitudinea în nodurile traseului: din atributul `ele` dacă există peste tot,
    altfel reconstruită din pantele segmentelor (pornind de la 0)."""
    elevs = [G.nodes[n].get("ele") for n in path]
    if all(e is not None and not math.isnan(e) for e in elevs):
        return [float(e) for e in elevs]
    prof = [0.0]
    for e in edges:
        prof.append(prof[-1] + e["length"] * (e.get("slope_pct") or 0.0) / 100.0)
    return prof


def find_route(G: nx.MultiDiGraph, origin, dest, weather_factor: float = 1.0,
               k: float = DEFAULT_K, speed_kmh: float = BASE_SPEED_KMH,
               ascent_threshold_m: float = ASCENT_THRESHOLD_M) -> dict:
    """Ruta optimă origin -> dest cu A*.

    Returnează:
        path, coords (x, y), latlon (lat, lon; None dacă graful nu le are),
        length_m   - distanța reală;
        cost       - costul total (metri "efectivi"; include panta ȘI vremea);
        ascent_m   - urcarea totală, fără zgomot (vezi routing/ascent.py);
        elevations - altitudinea în fiecare nod al traseului;
        time_min   - cost / viteză. ATENȚIE: costul include DEJA vremea (weather_factor
                     înmulțește penalizarea de urcare), deci time_min include vremea;
                     nu o aplicați a doua oară.
    """
    weight = make_weight(weather_factor, k)
    try:
        path = nx.astar_path(G, origin, dest, heuristic=make_heuristic(G), weight=weight)
    except (nx.NetworkXNoPath, nx.NodeNotFound) as exc:
        raise RouteNotFound(f"Nu există rută între {origin} și {dest}") from exc

    length = cost = 0.0
    edges_used: list = []
    coords: list = []
    latlon: list = []
    have_ll = True
    for a, b in zip(path[:-1], path[1:]):
        e = min(G[a][b].values(), key=lambda attrs: edge_cost(attrs, weather_factor, k))
        edges_used.append(e)
        length += e["length"]
        cost += edge_cost(e, weather_factor, k)
        shape = _edge_shape(G, a, b, e)
        coords.extend(shape if not coords else shape[1:])
        ll = _edge_latlon(G, a, b, e)
        if ll is None:
            have_ll = False
        elif have_ll:
            latlon.extend(ll if not latlon else ll[1:])
    if not coords:  # origin == dest
        n = G.nodes[origin]
        coords = [(n["x"], n["y"])]
        if "lat" in n:
            latlon = [(n["lat"], n["lon"])]
        else:
            have_ll = False

    profile = _elevation_profile(G, path, edges_used)
    return {
        "path": path,
        "coords": coords,
        "latlon": latlon if have_ll else None,
        "length_m": length,
        "cost": cost,
        "ascent_m": ascent_with_threshold(profile, ascent_threshold_m),
        "elevations": profile,
        "time_min": cost / (speed_kmh * 1000.0 / 60.0),
        "weather_factor": weather_factor,
    }


def coords_to_latlon(coords, crs):
    """Pentru grafuri din GeoDataFrame: [(x, y)] în CRS-ul grafului -> [(lat, lon)]."""
    from pyproj import Transformer

    t = Transformer.from_crs(crs, 4326, always_xy=True)
    return [(lat, lon) for lon, lat in (t.transform(x, y) for x, y in coords)]
