"""Legătura dintre Modulul 2 (rutare pe graf) și interfață.

Interfața cere un obiect cu metoda `calculeaza_ruta(depozit, comenzi, id_zona, factor_meteo) -> Ruta`
(vezi `interfata/contracte.py`). Clasa de aici doar traduce datele; algoritmul e al modulului 2:

- graful străzilor: `build_osm_graph` din `graf_nou/osm_loader.py` (străzi pentru bicicletă,
  sensuri unice, pante cu semn din DEM-ul modulului 3);
- rutarea, în una din două variante:
  * **completă** (`planner.plan_delivery`: A*, ordine cu nearest neighbor + 2-opt), dacă pachetul
    de rutare se importă complet din `grafuri/routing/` sau `grafuri/graf_nou/`;
  * **DEMO_Programare_3** (`multistop.order_stops` + `astar.find_route`: A* cu cost
    distanță × pantă × vreme, ordine cu nearest neighbor), până atunci.

Pantele din DEM se netezesc cu aceeași regulă ca în modulul 3 (`ml/analiza_spatiala/panta_strazi.py`):
lungime minimă 30 m și pantă limitată la ±10 %. Pe bucățile scurte de stradă, eroarea DEM-ului
(pixeli de 30 m) dădea altfel pante de peste 100 % într-un oraș plat.
"""
from __future__ import annotations

import math
from importlib import import_module
from pathlib import Path

from interfata import config
from interfata.contracte import Comanda, Depozit, Ruta

RADACINA = Path(__file__).resolve().parent.parent
CALE_STRAZI = RADACINA / "baza_date" / "cache_osm.json"
CALE_DEM = RADACINA / "ml" / "data" / "dem_timisoara.tif"        # de la modulul 3
PACHETE_COMPLETE = ("grafuri.routing", "grafuri.graf_nou")
PACHET_GRAF = "grafuri.graf_nou"
PACHET_DEMO = "grafuri.DEMO_Programare_3"
LUNGIME_MINIMA_M = 30.0      # ca în modulul 3
PANTA_MAXIMA = 10.0          # ca în modulul 3
PUNCTE_PROFIL = 60           # câte altitudini trimitem interfeței pentru profil


def _importa(nume: str, module: tuple[str, ...]):
    return tuple(import_module(f"{nume}.{m}") for m in module)


def _netezeste_pantele(G):
    """Aplică regula modulului 3 pe fiecare muchie: lungime minimă 30 m, pantă între −10 % și 10 %."""
    for _, _, d in G.edges(data=True):
        panta = (d.get("slope_pct") or 0.0) * d["length"] / max(d["length"], LUNGIME_MINIMA_M)
        d["slope_pct"] = max(-PANTA_MAXIMA, min(PANTA_MAXIMA, panta))


class RutareAStar:
    """Rutare pe străzile reale din Timișoara: A* cu cost distanță + pantă + vreme."""

    def __init__(self, cale_strazi: str | Path = CALE_STRAZI, cale_dem: str | Path | None = CALE_DEM,
                 viteza_kmh: float = config.VITEZA_CURIER_KMH, oprire_s: float = config.TIMP_OPRIRE_S):
        self.viteza_kmh = viteza_kmh
        self.oprire_s = oprire_s
        self._planner = None
        erori = []
        for nume in PACHETE_COMPLETE:
            try:
                osm_loader, self._planner = _importa(nume, ("osm_loader", "planner"))
                self.pachet, self.varianta = nume, "completă"
                break
            except Exception as exc:
                erori.append(f"{nume}: {type(exc).__name__}: {exc}")
        if self._planner is None:
            # Pachetul complet nu e urcat încă: graful din graf_nou + A* din DEMO_Programare_3.
            (osm_loader,) = _importa(PACHET_GRAF, ("osm_loader",))
            self._astar, self._multistop, self._noduri = _importa(PACHET_DEMO, ("astar", "multistop", "graph_builder"))
            self.pachet, self.varianta = PACHET_GRAF, "DEMO_Programare_3"
            print(f"[Modul 2] Rutare cu A* din {PACHET_DEMO} (pachetul complet lipsește: {' | '.join(erori)})")

        altitudine = None
        if cale_dem and Path(cale_dem).exists():
            # Fără DEM (sau fără rasterio) pantele sunt 0 și ruta ține cont doar de distanță.
            try:
                altitudine = import_module(f"{PACHET_GRAF}.elevation").dem_sampler(str(cale_dem))
            except Exception as exc:
                print(f"[Modul 2] Merg fără pante: DEM-ul nu se poate citi ({exc})")
        self.are_pante = altitudine is not None
        # Graful se construiește o singură dată (~1 s pentru Timișoara), nu la fiecare zonă.
        self.graf = osm_loader.build_osm_graph(str(cale_strazi), elevation=altitudine)
        _netezeste_pantele(self.graf)

    # ------------------------------------------------------------ contractul cu interfața
    def calculeaza_ruta(self, depozit: Depozit, comenzi: list[Comanda],
                        id_zona: str, factor_meteo: float) -> Ruta:
        start = (depozit.lat, depozit.lon)
        if not comenzi:
            return Ruta(id_zona, (start,), (), 0.0, 0.0)
        if self._planner is not None:
            return self._ruta_completa(depozit, comenzi, id_zona, factor_meteo)
        return self._ruta_demo(depozit, comenzi, id_zona, factor_meteo)

    def _ruta_completa(self, depozit, comenzi, id_zona, factor_meteo) -> Ruta:
        r = self._planner.plan_delivery(
            self.graf,
            {"nume": depozit.nume, "lat": depozit.lat, "lon": depozit.lon},
            [{"nume": c.id, "lat": c.lat, "lon": c.lon} for c in comenzi],
            weather_factor=factor_meteo, speed_kmh=self.viteza_kmh,
            service_min=0.0,          # timpul de oprire îl adunăm mai jos, o singură dată
            return_to_depot=True, method="astar",
        )
        distanta, urcare = float(r["distanta_m"]), float(r["urcare_m"])
        # Costul complet scumpește doar urcările pe vreme rea; interfața promite și
        # „timp pe traseu +X %”, deci timpul de mers se înmulțește cu factorul meteo.
        durata = r["durata_deplasare_min"] * 60.0 * factor_meteo + self.oprire_s * len(comenzi)
        return Ruta(id_zona, tuple((float(a), float(b)) for a, b in (r["coords_latlon"] or [(depozit.lat, depozit.lon)])),
                    tuple(str(o["nume"]) for o in r["ordine"]), distanta, durata, urcare,
                    100.0 * urcare / distanta if distanta else 0.0, self._profil(r.get("noduri_tur", [])))

    def _ruta_demo(self, depozit, comenzi, id_zona, factor_meteo) -> Ruta:
        G = self.graf
        proj = G.graph["proj"]

        def nod(lat, lon):
            x, y = (float(v) for v in proj.forward(lat, lon))
            return self._noduri.nearest_node(G, x, y)

        nod_depozit = nod(depozit.lat, depozit.lon)
        pe_nod: dict = {}
        for c in comenzi:
            pe_nod.setdefault(nod(c.lat, c.lon), []).append(c.id)
        # comenzile aflate chiar în nodul depozitului se livrează primele
        ordine_noduri = self._multistop.order_stops(G, nod_depozit, list(pe_nod), factor_meteo)
        tur = self._multistop.build_full_route(G, ordine_noduri, factor_meteo)

        ordine = list(pe_nod.pop(nod_depozit, []))
        for n in ordine_noduri[1:-1]:
            ordine.extend(pe_nod.pop(n, []))
        drum = [n for i, leg in enumerate(tur["legs"]) for n in (leg["path"] if i == 0 else leg["path"][1:])]
        viteza_m_s = self.viteza_kmh / 3.6
        # timpul DEMO_Programare_3 vine din cost (deja cu panta și vremea); îl rescalăm la viteza aplicației
        durata = tur["time_min"] * 60.0 * (250.0 / 60.0) / viteza_m_s + self.oprire_s * len(comenzi)
        distanta, urcare = float(tur["length_m"]), float(tur["ascent_m"])
        return Ruta(id_zona, self._polilinie(drum) or ((depozit.lat, depozit.lon),), tuple(ordine), distanta, durata,
                    urcare, 100.0 * urcare / distanta if distanta else 0.0, self._profil(drum))

    # ------------------------------------------------------------ geometrie
    def _polilinie(self, drum) -> tuple[tuple[float, float], ...]:
        """Traseul pe forma reală a străzilor: între două intersecții, punctele intermediare din OSM."""
        G, puncte = self.graf, []
        for a, b in zip(drum[:-1], drum[1:]):
            muchie = min(G[a][b].values(), key=lambda d: d["length"])
            segment = muchie.get("latlon") or [(G.nodes[a]["lat"], G.nodes[a]["lon"]), (G.nodes[b]["lat"], G.nodes[b]["lon"])]
            puncte.extend(segment if not puncte else segment[1:])
        return tuple((float(lat), float(lon)) for lat, lon in puncte)

    def _profil(self, drum) -> tuple[float, ...]:
        """Altitudinile (din DEM) ale intersecțiilor de pe traseu, rărite la cel mult `PUNCTE_PROFIL`."""
        if not self.are_pante or len(drum) < 2:
            return ()
        alt = [self.graf.nodes[n].get("ele") for n in drum]
        alt = [float(a) for a in alt if a is not None and not math.isnan(a)]
        pas = max(1, math.ceil(len(alt) / PUNCTE_PROFIL))
        return tuple(alt[::pas])
