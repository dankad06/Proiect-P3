"""Graful străzilor din baza_date/cache_osm.json (format Overpass / OSM JSON sau GeoJSON).

- noduri = intersecții și capete de stradă (nodurile intermediare doar dau forma străzii);
- se păstrează doar drumurile pe care se poate merge cu bicicleta;
- sensurile unice sunt respectate pentru bicicletă;
- panta fiecărui segment = (elev_final - elev_inițial) / max(lungime, 30 m), limitată la ±10%
  (regula Modulului 3), deci urcare pe un sens și coborâre pe celălalt;
- se păstrează doar cea mai mare componentă conectată (orice punct e accesibil din orice punct).
"""
from __future__ import annotations

import json
import math
from collections import Counter

import networkx as nx
import numpy as np

from .geo import LocalProjection

MIN_SLOPE_LENGTH_M = 30.0   # regula Modulului 3: panta se calculează pe cel puțin 30 m
MAX_SLOPE_PCT = 10.0        # regula Modulului 3: pantă limitată la ±10%

ALLOWED_HIGHWAYS = {
    "cycleway", "residential", "living_street", "service", "unclassified", "road", "track",
    "tertiary", "tertiary_link", "secondary", "secondary_link",
    "primary", "primary_link", "trunk", "trunk_link",
}
FOOT_TYPES = {"footway", "pedestrian", "path", "bridleway"}
BIKE_YES = {"yes", "designated", "permissive"}


def _bike_ok(tags: dict) -> bool:
    hw = tags.get("highway")
    if not hw:
        return False
    bicycle = tags.get("bicycle")
    if bicycle in ("no", "dismount", "private"):
        return False
    if tags.get("access") in ("no", "private") and bicycle not in BIKE_YES:
        return False
    if hw in FOOT_TYPES:
        return bicycle in BIKE_YES
    return hw in ALLOWED_HIGHWAYS


def _direction(tags: dict) -> str:
    """'both' | 'forward' | 'backward' pentru bicicletă."""
    v = tags.get("oneway:bicycle", tags.get("oneway"))
    if v is None:
        return "forward" if tags.get("junction") in ("roundabout", "circular") else "both"
    v = str(v).lower()
    if v in ("no", "false", "0"):
        return "both"
    if v == "-1":
        return "backward"
    if v in ("yes", "true", "1"):
        for key in ("cycleway", "cycleway:left", "cycleway:right", "cycleway:both"):
            if str(tags.get(key, "")).startswith("opposite"):
                return "both"
        return "forward"
    return "both"


def read_osm(path):
    """Citește fișierul și întoarce (noduri {id: (lat, lon)}, drumuri [(id, [noduri], taguri)])."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    nodes: dict = {}
    ways: list = []

    if isinstance(data, dict) and data.get("type") == "FeatureCollection":
        for i, feat in enumerate(data.get("features", [])):
            geom = feat.get("geometry") or {}
            lines = ([geom["coordinates"]] if geom.get("type") == "LineString"
                     else geom.get("coordinates", []) if geom.get("type") == "MultiLineString" else [])
            for line in lines:
                ids = []
                for lon, lat, *_ in line:
                    nid = (round(lat, 7), round(lon, 7))
                    nodes[nid] = (lat, lon)
                    ids.append(nid)
                ways.append((i, ids, feat.get("properties") or {}))
        return nodes, ways

    if isinstance(data, dict) and "elements" in data:
        elements = data["elements"]
    elif isinstance(data, list):
        elements = data
    else:
        raise ValueError("Format necunoscut pentru cache_osm.json (aștept Overpass 'elements' "
                         "sau GeoJSON FeatureCollection).")

    for el in elements:
        t = el.get("type")
        if t == "node" and "lat" in el and "lon" in el:
            nodes[el["id"]] = (el["lat"], el["lon"])
        elif t == "way":
            ids, geom = el.get("nodes"), el.get("geometry")
            if geom and ids and len(geom) == len(ids):
                for nid, g in zip(ids, geom):
                    if g:
                        nodes[nid] = (g["lat"], g["lon"])
            elif geom and not ids:
                ids = []
                for g in geom:
                    nid = (round(g["lat"], 7), round(g["lon"], 7))
                    nodes[nid] = (g["lat"], g["lon"])
                    ids.append(nid)
            if ids:
                ways.append((el.get("id"), ids, el.get("tags") or {}))
    return nodes, ways


def build_osm_graph(path: str, elevation=None, largest_component: bool = True,
                    bike_only: bool = True) -> nx.MultiDiGraph:
    """Construiește graful de rutare.

    elevation: None (pante = 0), dict {id_nod: metri} sau funcție f(lons, lats) -> metri
               (ex. routing.elevation.dem_sampler("dem.tif")).
    """
    nodes, ways = read_osm(path)

    kept = []
    for wid, ids, tags in ways:
        if not tags.get("highway") or (bike_only and not _bike_ok(tags)):
            continue
        ids = [n for n in ids if n in nodes]
        if len(ids) >= 2:
            kept.append((ids, tags))
    if not kept:
        raise ValueError("Nu am găsit străzi utilizabile în fișier.")

    used = {n for ids, _ in kept for n in ids}
    lat0 = float(np.mean([nodes[n][0] for n in used]))
    lon0 = float(np.mean([nodes[n][1] for n in used]))
    proj = LocalProjection(lat0, lon0)
    order = list(used)
    xs, ys = proj.forward([nodes[n][0] for n in order], [nodes[n][1] for n in order])
    xy = {n: (float(x), float(y)) for n, x, y in zip(order, xs, ys)}

    # noduri "cheie": capete de stradă și intersecții
    occ = Counter(n for ids, _ in kept for n in ids)
    key = {n for n, c in occ.items() if c >= 2}
    for ids, _ in kept:
        key.add(ids[0])
        key.add(ids[-1])

    edges = []  # (u, v, ids_segment, tags, direction)
    for ids, tags in kept:
        direction = _direction(tags)
        start = 0
        for i in range(1, len(ids)):
            if ids[i] in key:
                seg = ids[start:i + 1]
                start = i
                if seg[0] != seg[-1]:
                    edges.append((seg, tags, direction))

    node_ids = list({n for seg, _, _ in edges for n in (seg[0], seg[-1])})
    ele = {}
    if elevation is not None:
        lats = [nodes[n][0] for n in node_ids]
        lons = [nodes[n][1] for n in node_ids]
        if callable(elevation):
            arr = np.asarray(elevation(np.array(lons), np.array(lats)), dtype=float)
        else:
            arr = np.array([elevation.get(n, np.nan) for n in node_ids], dtype=float)
        ele = dict(zip(node_ids, arr))

    G = nx.MultiDiGraph()
    G.graph["crs"] = None
    G.graph["proj"] = proj
    G.graph["has_elevation"] = elevation is not None
    for n in node_ids:
        G.add_node(n, x=xy[n][0], y=xy[n][1], lat=nodes[n][0], lon=nodes[n][1],
                   ele=ele.get(n))

    for seg, tags, direction in edges:
        shape = [xy[n] for n in seg]
        length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(shape[:-1], shape[1:]))
        if length <= 0:
            continue
        latlon = [nodes[n] for n in seg]
        u, v = seg[0], seg[-1]
        slope = 0.0
        if elevation is not None:
            diff = ele.get(v, np.nan) - ele.get(u, np.nan)
            if not math.isnan(diff):
                slope = diff / max(length, MIN_SLOPE_LENGTH_M) * 100.0
                slope = max(-MAX_SLOPE_PCT, min(MAX_SLOPE_PCT, slope))
        attrs = dict(length=length, highway=tags.get("highway"), name=tags.get("name"))
        if direction in ("both", "forward"):
            G.add_edge(u, v, slope_pct=slope, shape=shape, latlon=latlon, **attrs)
        if direction in ("both", "backward"):
            G.add_edge(v, u, slope_pct=-slope, shape=shape[::-1], latlon=latlon[::-1], **attrs)

    if largest_component:
        comp = max(nx.strongly_connected_components(G), key=len)
        G = G.subgraph(comp).copy()
    return G
