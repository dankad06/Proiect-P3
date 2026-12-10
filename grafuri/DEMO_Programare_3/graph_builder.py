"""Construirea grafului de transport (MultiDiGraph) din segmentele de drum.

Intrare: un GeoDataFrame cu coloanele
    u, v        - id-urile nodurilor de la capetele segmentului
    geom        - LineString (sau coloana de geometrie activă)
    length_m    - lungimea în metri (opțional; altfel se ia din geometrie)
    highway     - tipul drumului OSM (opțional)
    slope_pct   - panta în % pe sensul u -> v, + = urcare (de la Modulul 3; opțional)
    oneway      - sens unic (opțional, folosit doar dacă respect_oneway=True)

IMPORTANT: lucrați într-un CRS proiectat (ex. EPSG:3844 - Stereo70), ca
distanțele euclidiene (euristica A*) să fie în metri.
"""
from __future__ import annotations

import math

import networkx as nx
import numpy as np
from shapely.geometry import LineString


def _num(value, default=0.0):
    """Convertește la float; NaN/None -> default."""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    return default if math.isnan(value) else value


def _truthy(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"yes", "true", "1", "-1"}
    return bool(value) and not (isinstance(value, float) and math.isnan(value))


def build_graph(edges_gdf, geom_col: str = "geom", bidirectional: bool = True,
                respect_oneway: bool = False) -> nx.MultiDiGraph:
    """Construiește graful orientat din segmente.

    bidirectional=True : fiecare segment se adaugă în ambele sensuri, cu panta
        cu semn opus pe sensul invers (urcare <-> coborâre). Folosiți False
        dacă datele conțin deja ambele sensuri ca rânduri separate (ex. OSMnx).
    respect_oneway=True : segmentele cu oneway adevărat nu primesc sensul invers.
    """
    missing = {"u", "v"} - set(edges_gdf.columns)
    if missing:
        raise ValueError(f"Lipsesc coloanele: {sorted(missing)}")
    if geom_col not in edges_gdf.columns:
        geom_col = edges_gdf.geometry.name

    G = nx.MultiDiGraph()
    G.graph["crs"] = getattr(edges_gdf, "crs", None)

    for row in edges_gdf.to_dict("records"):
        geom = row[geom_col]
        if geom is None or geom.is_empty:
            continue
        coords = list(geom.coords)
        u, v = row["u"], row["v"]
        G.add_node(u, x=coords[0][0], y=coords[0][1])
        G.add_node(v, x=coords[-1][0], y=coords[-1][1])

        length = _num(row.get("length_m"), default=geom.length)
        if length <= 0:
            length = geom.length
        slope = _num(row.get("slope_pct"), default=0.0)
        highway = row.get("highway")

        G.add_edge(u, v, length=length, slope_pct=slope, highway=highway, geometry=geom)

        is_oneway = respect_oneway and _truthy(row.get("oneway"))
        if bidirectional and not is_oneway:
            G.add_edge(v, u, length=length, slope_pct=-slope, highway=highway,
                       geometry=LineString(coords[::-1]))
    return G


def nearest_node(G: nx.MultiDiGraph, x: float, y: float):
    """Cel mai apropiat nod al grafului de punctul (x, y), în CRS-ul grafului."""
    cache = G.graph.get("_nn_cache")
    if cache is None or cache[0] != G.number_of_nodes():
        ids = list(G.nodes)
        xy = np.array([[G.nodes[n]["x"], G.nodes[n]["y"]] for n in ids])
        cache = (G.number_of_nodes(), ids, xy)
        G.graph["_nn_cache"] = cache
    _, ids, xy = cache
    return ids[int(np.argmin((xy[:, 0] - x) ** 2 + (xy[:, 1] - y) ** 2))]


def nearest_node_lonlat(G: nx.MultiDiGraph, lon: float, lat: float):
    """Ca nearest_node, dar primește coordonate WGS84 (ex. click pe hartă)."""
    from pyproj import Transformer

    crs = G.graph.get("crs")
    if crs is None:
        raise ValueError("Graful nu are CRS setat (G.graph['crs']).")
    x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(lon, lat)
    return nearest_node(G, x, y)


def load_edges_from_postgis(conn_str: str, sql: str, geom_col: str = "geom"):
    """Citește segmentele direct din PostGIS (dacă Modulul 1 le oferă așa).

    Exemplu:
        load_edges_from_postgis(
            "postgresql://user:parola@localhost:5432/ecoroute",
            "SELECT u, v, length_m, highway, slope_pct, geom FROM road_edges")
    """
    import geopandas as gpd
    from sqlalchemy import create_engine

    engine = create_engine(conn_str)
    return gpd.read_postgis(sql, engine, geom_col=geom_col)
