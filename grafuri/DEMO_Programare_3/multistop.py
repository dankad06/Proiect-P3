"""Extensie: ordonarea opririlor unui curier (nearest neighbor) folosind costul A*/Dijkstra."""
from __future__ import annotations

import math

import networkx as nx

from .astar import find_route
from .cost import DEFAULT_K, make_weight


def cost_matrix(G, stops, weather_factor: float = 1.0, k: float = DEFAULT_K) -> dict:
    """Costul minim între toate perechile de opriri: {(a, b): cost}."""
    weight = make_weight(weather_factor, k)
    matrix = {}
    for s in stops:
        dist = nx.single_source_dijkstra_path_length(G, s, weight=weight)
        for t in stops:
            matrix[(s, t)] = dist.get(t, math.inf)
    return matrix


def order_stops(G, depot, stops, weather_factor: float = 1.0, k: float = DEFAULT_K,
                return_to_depot: bool = True) -> list:
    """Ordinea de vizitare (nearest neighbor), pornind din depozit."""
    nodes = [depot] + [s for s in stops if s != depot]
    m = cost_matrix(G, nodes, weather_factor, k)
    order, current, remaining = [depot], depot, set(nodes[1:])
    while remaining:
        current = min(remaining, key=lambda s: m[(current, s)])
        order.append(current)
        remaining.remove(current)
    if return_to_depot:
        order.append(depot)
    return order


def build_full_route(G, order, weather_factor: float = 1.0, k: float = DEFAULT_K) -> dict:
    """Concatenează rutele A* dintre opririle consecutive."""
    legs = [find_route(G, a, b, weather_factor, k) for a, b in zip(order[:-1], order[1:])]
    coords = []
    for leg in legs:
        coords.extend(leg["coords"] if not coords else leg["coords"][1:])
    return {
        "order": order,
        "legs": legs,
        "coords": coords,
        "length_m": sum(l["length_m"] for l in legs),
        "cost": sum(l["cost"] for l in legs),
        "ascent_m": sum(l["ascent_m"] for l in legs),
        "time_min": sum(l["time_min"] for l in legs),
    }
