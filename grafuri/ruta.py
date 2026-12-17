"""Planificator de ture de livrare (Modulul 2).

Primește un depozit și o listă de adrese, găsește cel mai bun traseu cu A*
(depozit -> toate adresele -> înapoi la depozit) și scrie harta.

Exemple:
    python grafuri/ruta.py --cerere grafuri/cerere_exemplu.json
    python grafuri/ruta.py --cerere grafuri/cerere_exemplu.json --meteo ploaie --dem dem.tif
    python grafuri/ruta.py --cerere grafuri/cerere_exemplu.json --fara-intoarcere --json rezultat.json

cerere.json:
    {"depozit": {"nume": "Depozit Central", "lat": 45.7537, "lon": 21.2257},
     "adrese":  [{"nume": "Client 1", "lat": 45.7664, "lon": 21.2273}, ...]}
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # găsește pachetul routing/

from routing import ASCENT_THRESHOLD_M, DEFAULT_K, build_osm_graph, parse_weather, plan_delivery, save_map


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cerere", required=True, help="fișier JSON cu depozitul și adresele")
    p.add_argument("--graf", default="baza_date/cache_osm.json", help="străzile OSM (JSON)")
    p.add_argument("--dem", help="raster DEM (GeoTIFF) pentru pante; fără el, pantele sunt 0")
    p.add_argument("--meteo", default="senin",
                   help="senin | ceata | burnita | ploaie | furtuna | ninsoare | un număr >= 1")
    p.add_argument("--k", type=float, default=DEFAULT_K, help="cât penalizează urcarea (implicit 0.15)")
    p.add_argument("--viteza", type=float, default=15.0, help="viteza medie, km/h (implicit 15)")
    p.add_argument("--prag-urcare", type=float, default=ASCENT_THRESHOLD_M,
                   help="urcarea se numără doar după o creștere de cel puțin atâția metri (implicit 3)")
    p.add_argument("--serviciu", type=float, default=2.0, help="minute pierdute la fiecare adresă")
    p.add_argument("--metoda", choices=["astar", "dijkstra"], default="astar",
                   help="cum se calculează matricea de costuri (dijkstra e mai rapid pe multe adrese)")
    p.add_argument("--fara-intoarcere", action="store_true", help="nu se mai întoarce la depozit")
    p.add_argument("--harta", default="traseu.html", help="fișierul hărții (HTML)")
    p.add_argument("--json", help="salvează rezultatul și în acest fișier JSON")
    a = p.parse_args(argv)

    with open(a.cerere, encoding="utf-8") as f:
        cerere = json.load(f)

    elevation = None
    if a.dem:
        from routing.elevation import dem_sampler
        elevation = dem_sampler(a.dem)
    else:
        print("ATENȚIE: nu ați dat --dem, deci toate pantele sunt 0 și traseul ține cont doar de distanță.")

    t0 = time.time()
    print(f"Construiesc graful din {a.graf} ...")
    G = build_osm_graph(a.graf, elevation=elevation)
    print(f"  {G.number_of_nodes()} intersecții, {G.number_of_edges()} segmente ({time.time() - t0:.1f} s)")

    r = plan_delivery(G, cerere["depozit"], cerere["adrese"],
                      weather_factor=parse_weather(a.meteo), k=a.k, speed_kmh=a.viteza,
                      service_min=a.serviciu, method=a.metoda, ascent_threshold_m=a.prag_urcare,
                      return_to_depot=not a.fara_intoarcere)

    print("\nOrdinea livrărilor:")
    print(f"  0. {r['depozit']['nume']} (plecare)")
    for o in r["ordine"]:
        print(f"  {o['pozitie']}. {o['nume']}  (+{o['tronson_m'] / 1000:.2f} km, {o['tronson_min']:.1f} min)")
    if r["se_intoarce_la_depozit"]:
        print(f"  {len(r['ordine']) + 1}. {r['depozit']['nume']} (întoarcere)")
    print(f"\nDistanță totală: {r['distanta_km']:.2f} km")
    print(f"Urcare totală:   {r['urcare_m']:.0f} m (creșteri sub {a.prag_urcare:g} m ignorate)")
    print(f"Durată:          {r['durata_totala_min']:.0f} min "
          f"({r['durata_deplasare_min']:.0f} pe drum + {a.serviciu:g} min x {len(r['ordine'])} adrese)")

    save_map(r, a.harta)
    print(f"Harta: {a.harta}  (deschideți-o în browser)")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=2)
        print(f"Rezultat JSON: {a.json}")
    return r


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
