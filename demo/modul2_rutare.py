"""Demo Modulul 2 · Analiză pe grafuri (NetworkX + A*).

Arată: graful străzilor din Timișoara, ruta optimă A* a unui curier (depozit → toate adresele →
depozit) și cum se schimbă costul pe vreme rea. Salvează harta traseului (HTML) și o deschide.

Rulare, din rădăcina proiectului:
    python -m demo.modul2_rutare               (adaugă --fara-browser ca să nu deschidă harta)
"""
import time

from demo.comun import IESIRE, date_livrare, deschide, titlu

from grafuri.routing.mapview import save_map
from grafuri.rutare import RutareAStar

NR_ADRESE = 8        # câte adrese primește curierul din demo


def main():
    titlu("1. Graful străzilor (OpenStreetMap, doar străzi pe care se merge cu bicicleta)")
    t = time.time()
    rutare = RutareAStar()
    G = rutare.graf
    print(f"  {G.number_of_nodes()} intersecții, {G.number_of_edges()} muchii orientate (sensurile unice respectate)")
    print(f"  pante din DEM: {'da' if rutare.are_pante else 'nu'} · construit în {time.time() - t:.1f} s · varianta: {rutare.varianta}")

    sursa, depozit, comenzi, eticheta = date_livrare()
    comenzi = comenzi[:NR_ADRESE]
    titlu(f"2. Tura unui curier: {depozit.nume}, {len(comenzi)} adrese ({eticheta})")
    rezultate = {}
    for vreme, factor in (("senin", 1.0), ("ploaie", 1.2), ("ninsoare", 1.45)):
        t = time.time()
        ruta = rutare.calculeaza_ruta(depozit, comenzi, "A", factor)
        rezultate[vreme] = ruta
        print(f"  {vreme:9s} (×{factor:.2f}): {ruta.distanta_m / 1000:5.2f} km · {ruta.durata_s / 60:4.0f} min · "
              f"urcare {ruta.urcare_m:4.1f} m · calculat în {time.time() - t:.2f} s")

    ruta = rezultate["senin"]
    dupa_id = {c.id: c for c in comenzi}
    titlu("3. Ordinea livrărilor (A* între opriri, cost = distanță + urcare × vreme, ordine cu 2-opt)")
    print(f"  0. {depozit.nume} (plecare)")
    for i, cid in enumerate(ruta.ordine_comenzi, 1):
        print(f"  {i}. {dupa_id[cid].destinatie}")
    print(f"  {len(ruta.ordine_comenzi) + 1}. {depozit.nume} (întoarcere)")

    IESIRE.mkdir(exist_ok=True)
    cale = IESIRE / "modul2_traseu.html"
    save_map({
        "depozit": {"nume": depozit.nume, "lat": depozit.lat, "lon": depozit.lon},
        "ordine": [{"pozitie": i, "nume": dupa_id[cid].destinatie, "lat": dupa_id[cid].lat, "lon": dupa_id[cid].lon}
                   for i, cid in enumerate(ruta.ordine_comenzi, 1)],
        "coords_latlon": list(ruta.puncte),
        "distanta_km": ruta.distanta_m / 1000, "urcare_m": ruta.urcare_m,
        "durata_totala_min": ruta.durata_s / 60,
        "durata_deplasare_min": (ruta.durata_s - rutare.oprire_s * len(comenzi)) / 60, "weather_factor": 1.0,
    }, str(cale))
    deschide(cale)


if __name__ == "__main__":
    main()
