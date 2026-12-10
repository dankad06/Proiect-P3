"""Căutarea rutei cu A* și formatarea rezultatului pentru Modulul 4."""
from __future__ import annotations

import math

import networkx as nx

from .cost import DEFAULT_K, edge_cost, make_weight

BASE_SPEED_M_PER_MIN = 250.0   # ~15 km/h cu bicicleta


class RouteNotFound(Exception):
    """Nu există drum între cele două noduri."""


def make_heuristic(G: nx.MultiDiGraph):
    """Distanța euclidiană în linie dreaptă (metri, dacă CRS-ul e proiectat)."""
    def h(a, b):
        return math.hypot(G.nodes[a]["x"] - G.nodes[b]["x"],
                          G.nodes[a]["y"] - G.nodes[b]["y"])
    return h


def find_route(G: nx.MultiDiGraph, origin, dest, weather_factor: float = 1.0,
               k: float = DEFAULT_K) -> dict:
    """Ruta optimă origin -> dest.

    Returnează dict cu:
        path          - lista de id-uri de noduri
        coords        - lista de (x, y) a traseului, în CRS-ul grafului
        length_m      - distanța reală în metri
        cost          - costul total (metri "efectivi")
        ascent_m      - urcarea totală în metri
        time_min      - timp estimat, la ~15 km/h, scalat cu costul
        weather_factor
    """
    weight = make_weight(weather_factor, k)
    try:
        path = nx.astar_path(G, origin, dest, heuristic=make_heuristic(G), weight=weight)
    except (nx.NetworkXNoPath, nx.NodeNotFound) as exc:
        raise RouteNotFound(f"Nu există rută între {origin} și {dest}") from exc

    length = cost = ascent = 0.0
    coords: list[tuple[float, float]] = []
    for a, b in zip(path[:-1], path[1:]):
        # muchia paralelă cea mai ieftină, aceeași aleasă de A*
        e = min(G[a][b].values(), key=lambda attrs: edge_cost(attrs, weather_factor, k))
        length += e["length"]
        cost += edge_cost(e, weather_factor, k)
        ascent += e["length"] * max(e.get("slope_pct") or 0.0, 0.0) / 100.0
        seg = list(e["geometry"].coords) if e.get("geometry") is not None else [
            (G.nodes[a]["x"], G.nodes[a]["y"]), (G.nodes[b]["x"], G.nodes[b]["y"])]
        coords.extend(seg if not coords else seg[1:])
    if not coords:  # origin == dest
        coords = [(G.nodes[origin]["x"], G.nodes[origin]["y"])]

    return {
        "path": path,
        "coords": coords,
        "length_m": length,
        "cost": cost,
        "ascent_m": ascent,
        "time_min": cost / BASE_SPEED_M_PER_MIN,
        "weather_factor": weather_factor,
    }


def coords_to_latlon(coords, crs):
    """Transformă [(x, y), ...] din CRS-ul grafului în [(lat, lon), ...] (pentru Folium)."""
    from pyproj import Transformer

    t = Transformer.from_crs(crs, 4326, always_xy=True)
    return [(lat, lon) for lon, lat in (t.transform(x, y) for x, y in coords)]
