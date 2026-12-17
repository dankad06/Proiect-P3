# Modulul 2 - Rutare (NetworkX + A*)

## Instalare
    python -m venv .venv
    .venv\Scripts\activate        # Windows  (Mac/Linux: source .venv/bin/activate)
    pip install -r requirements.txt

## Folosire
    python grafuri/ruta.py --cerere grafuri/cerere_exemplu.json
    python grafuri/ruta.py --cerere grafuri/cerere_exemplu.json --meteo ploaie --dem dem.tif
    python grafuri/ruta.py --cerere grafuri/cerere_exemplu.json --fara-intoarcere --json rezultat.json

(rulați din rădăcina proiectului)
Străzile se citesc din `baza_date/cache_osm.json`. Rezultatul: ordinea livrărilor, distanța, urcarea,
durata și harta `traseu.html` (se deschide în browser).

## Din cod (Modulul 4)
    from routing import build_osm_graph, plan_delivery, parse_weather, save_map

    G = build_osm_graph("baza_date/cache_osm.json")          # opțional: elevation=dem_sampler("dem.tif")
    r = plan_delivery(G, depozit, adrese, weather_factor=parse_weather("ploaie"))
    # r["ordine"], r["distanta_km"], r["durata_totala_min"], r["coords_latlon"]
    save_map(r, "traseu.html")

## Teste
    python -m pytest grafuri/tests
