"""Demo: graf sintetic 15x15 cu un deal în mijloc. Rulare: python demo.py"""
import math

import geopandas as gpd
from shapely.geometry import LineString

from routing import build_graph, coords_to_latlon, find_route, nearest_node

N, STEP = 15, 100.0
X0, Y0 = 500000.0, 300000.0  # coordonate Stereo70 aproximative


def height(i, j):  # deal gaussian în centru, 40 m
    return 40 * math.exp(-(((i - 7) ** 2 + (j - 7) ** 2) / 8.0))


def nid(i, j):
    return i * N + j


rows = []
for i in range(N):
    for j in range(N):
        for di, dj in ((1, 0), (0, 1)):
            a, b = (i, j), (i + di, j + dj)
            if b[0] >= N or b[1] >= N:
                continue
            pa = (X0 + a[0] * STEP, Y0 + a[1] * STEP)
            pb = (X0 + b[0] * STEP, Y0 + b[1] * STEP)
            slope = (height(*b) - height(*a)) / STEP * 100  # % pe sensul a -> b
            rows.append({"u": nid(*a), "v": nid(*b), "geom": LineString([pa, pb]),
                         "length_m": STEP, "slope_pct": slope, "highway": "residential"})

G = build_graph(gpd.GeoDataFrame(rows, geometry="geom", crs="EPSG:3844"))
start = nearest_node(G, X0, Y0 + 7 * STEP)
end = nearest_node(G, X0 + 14 * STEP, Y0 + 7 * STEP)

for wf, label in ((1.0, "senin"), (1.3, "ploaie")):
    r = find_route(G, start, end, weather_factor=wf)
    print(f"{label:7s} lungime={r['length_m']:.0f} m  cost={r['cost']:.0f}  "
          f"urcare={r['ascent_m']:.1f} m  timp={r['time_min']:.1f} min  noduri={len(r['path'])}")

print("Primele puncte (lat, lon):", coords_to_latlon(r["coords"][:2], G.graph["crs"]))
