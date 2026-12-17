"""Modulul 2 - Rutare pe graf (NetworkX + A*) pentru EcoRoute Dispatcher."""
from .geo import LocalProjection
from .graph_builder import build_graph, nearest_node, nearest_node_lonlat, load_edges_from_postgis
from .osm_loader import build_osm_graph
from .cost import edge_cost, make_weight, parse_weather, weather_code_to_factor, DEFAULT_K
from .ascent import ascent_with_threshold, ASCENT_THRESHOLD_M
from .astar import find_route, coords_to_latlon, RouteNotFound, BASE_SPEED_KMH
from .planner import plan_delivery, order_stops, cost_matrix, build_full_route, snap_point
from .mapview import save_map

__all__ = [
    "LocalProjection", "build_graph", "nearest_node", "nearest_node_lonlat",
    "load_edges_from_postgis", "build_osm_graph", "edge_cost", "make_weight", "parse_weather",
    "weather_code_to_factor", "DEFAULT_K", "find_route", "coords_to_latlon", "RouteNotFound", "BASE_SPEED_KMH",
    "ascent_with_threshold", "ASCENT_THRESHOLD_M",
    "plan_delivery", "order_stops", "cost_matrix", "build_full_route", "snap_point", "save_map",
]
