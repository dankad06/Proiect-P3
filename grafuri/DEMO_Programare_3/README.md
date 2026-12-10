# Modulul 2 - Rutare (NetworkX + A*)

## Instalare
    python -m venv .venv
    .venv\Scripts\activate        # Windows  (Mac/Linux: source .venv/bin/activate)
    pip install -r requirements.txt

## Rulare
    python demo.py                # exemplu pe graf sintetic
    python -m pytest              # teste

## Folosire (pentru colegi)
    from routing import build_graph, nearest_node_lonlat, find_route, coords_to_latlon

    G = build_graph(edges_gdf)                    # coloane: u, v, geom, length_m, highway, slope_pct
    s = nearest_node_lonlat(G, 24.15, 45.80)      # lon, lat
    t = nearest_node_lonlat(G, 24.17, 45.79)
    r = find_route(G, s, t, weather_factor=1.3)   # r["path"], r["coords"], r["length_m"], r["cost"]
    latlon = coords_to_latlon(r["coords"], G.graph["crs"])   # pentru Folium

## Contract cu ceilalți
- Modulul 1: segmente cu u, v, geom, length_m, highway (CRS proiectat, ex. EPSG:3844)
- Modulul 3: slope_pct pe segment, pe sensul u -> v (+ = urcare)
- Modulul 4: weather_factor (>= 1) sau weather_code_to_factor(cod_open_meteo)
