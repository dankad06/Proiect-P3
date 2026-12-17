"""Legătura dintre Modulul 2 (pachetul `grafuri/routing/`) și interfață.

Interfața cere un obiect cu metoda `calculeaza_ruta(depozit, comenzi, id_zona, factor_meteo) -> Ruta`
(vezi `interfata/contracte.py`). Clasa de aici doar traduce datele; algoritmul e al modulului 2:

- `build_osm_graph`: graful străzilor pentru bicicletă, cu sensurile unice și pantele din DEM-ul
  modulului 3 (lungime minimă 30 m, pantă limitată la ±10 %);
- `plan_delivery`: A* între opriri, ordinea livrărilor cu nearest neighbor + 2-opt, urcarea
  totală fără zgomotul DEM-ului (creșterile sub 3 m sunt ignorate).
"""
from __future__ import annotations

import math
from pathlib import Path

from interfata import config
from interfata.contracte import Comanda, Depozit, Ruta

RADACINA = Path(__file__).resolve().parent.parent
CALE_STRAZI = RADACINA / "baza_date" / "cache_osm.json"
CALE_DEM = RADACINA / "ml" / "data" / "dem_timisoara.tif"        # de la modulul 3
PUNCTE_PROFIL = 60           # câte altitudini trimitem interfeței pentru profil


class RutareAStar:
    """Rutare pe străzile reale din Timișoara: A* cu cost distanță + pantă + vreme."""

    def __init__(self, cale_strazi: str | Path = CALE_STRAZI, cale_dem: str | Path | None = CALE_DEM,
                 viteza_kmh: float = config.VITEZA_CURIER_KMH, oprire_s: float = config.TIMP_OPRIRE_S):
        from grafuri.routing import build_osm_graph, plan_delivery

        self._plan_delivery = plan_delivery
        self.viteza_kmh = viteza_kmh
        self.oprire_s = oprire_s
        self.varianta = "grafuri/routing"

        self._altitudine = None
        if cale_dem and Path(cale_dem).exists():
            # Fără DEM (sau fără rasterio) pantele sunt 0 și ruta ține cont doar de distanță.
            try:
                from grafuri.routing.elevation import dem_sampler
                self._altitudine = dem_sampler(str(cale_dem))
            except Exception as exc:
                print(f"[Modul 2] Merg fără pante: DEM-ul nu se poate citi ({exc})")
        self.are_pante = self._altitudine is not None
        # Graful se construiește o singură dată (~1 s pentru Timișoara), nu la fiecare zonă.
        self.graf = build_osm_graph(str(cale_strazi), elevation=self._altitudine)

    def calculeaza_ruta(self, depozit: Depozit, comenzi: list[Comanda],
                        id_zona: str, factor_meteo: float) -> Ruta:
        start = (depozit.lat, depozit.lon)
        if not comenzi:
            return Ruta(id_zona, (start,), (), 0.0, 0.0)

        r = self._plan_delivery(
            self.graf,
            {"nume": depozit.nume, "lat": depozit.lat, "lon": depozit.lon},
            [{"nume": c.id, "lat": c.lat, "lon": c.lon} for c in comenzi],
            weather_factor=factor_meteo, speed_kmh=self.viteza_kmh,
            service_min=0.0,          # timpul de oprire îl adunăm mai jos, o singură dată
            return_to_depot=True, method="astar",
        )
        distanta, urcare = float(r["distanta_m"]), float(r["urcare_m"])
        puncte = tuple((float(lat), float(lon)) for lat, lon in (r["coords_latlon"] or [start]))

        # Timpul pe drum al modulului 2 = timpul pe teren plat + penalizarea urcărilor (care ține
        # cont deja de vreme). Interfața promite în plus „timp pe traseu +X %” pe vreme rea, așa că
        # factorul meteo se aplică o singură dată, doar pe timpul pe teren plat.
        plat_min = distanta / (self.viteza_kmh * 1000.0 / 60.0)
        urcari_min = max(0.0, float(r["durata_deplasare_min"]) - plat_min)
        durata = (plat_min * factor_meteo + urcari_min) * 60.0 + self.oprire_s * len(comenzi)

        return Ruta(
            id_zona=id_zona,
            puncte=puncte,
            ordine_comenzi=tuple(str(o["nume"]) for o in r["ordine"]),
            distanta_m=distanta,
            durata_s=durata,
            urcare_m=urcare,
            panta_medie_pct=100.0 * urcare / distanta if distanta else 0.0,
            profil_altitudine=self._profil(puncte),
        )

    def _profil(self, puncte) -> tuple[float, ...]:
        """Altitudinile din DEM de-a lungul traseului, rărite la cel mult `PUNCTE_PROFIL`."""
        if self._altitudine is None or len(puncte) < 2:
            return ()
        pas = max(1, math.ceil(len(puncte) / PUNCTE_PROFIL))
        alese = puncte[::pas]
        valori = self._altitudine([lon for _, lon in alese], [lat for lat, _ in alese])
        return tuple(float(v) for v in valori if v is not None and not math.isnan(v))
