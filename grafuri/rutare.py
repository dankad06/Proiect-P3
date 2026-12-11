"""Legătura dintre Modulul 2 (rutare pe graf) și interfață.

Interfața cere un obiect cu metoda `calculeaza_ruta(depozit, comenzi, id_zona, factor_meteo) -> Ruta`
(vezi `interfata/contracte.py`). Clasa de aici doar traduce datele:

    Depozit + Comanda[]  →  plan_delivery(G, depozit, adrese, ...)  →  Ruta

Algoritmul (graful, costul, A*, ordinea opririlor) rămâne în pachetul de rutare al modulului 2:
`osm_loader.build_osm_graph` și `planner.plan_delivery`. Pachetul e căutat în `grafuri/routing/`,
apoi în `grafuri/graf_nou/`.
"""
from __future__ import annotations

from importlib import import_module
from pathlib import Path

from interfata import config
from interfata.contracte import Comanda, Depozit, Ruta

RADACINA = Path(__file__).resolve().parent.parent
CALE_STRAZI = RADACINA / "baza_date" / "cache_osm.json"
CALE_DEM = RADACINA / "ml" / "data" / "dem_timisoara.tif"   # va veni de la modulul 3
PACHETE = ("grafuri.routing", "grafuri.graf_nou")


def _incarca_pachetul():
    """(osm_loader, planner, nume_pachet) din primul pachet care se importă complet."""
    erori = []
    for nume in PACHETE:
        try:
            return import_module(f"{nume}.osm_loader"), import_module(f"{nume}.planner"), nume
        except Exception as exc:
            erori.append(f"{nume}: {type(exc).__name__}: {exc}")
    raise ImportError("Pachetul de rutare nu se poate importa. " + " | ".join(erori))


class RutareAStar:
    """Rutare pe străzile reale din Timișoara: A* cu cost distanță + pantă + vreme."""

    def __init__(self, cale_strazi: str | Path = CALE_STRAZI, cale_dem: str | Path | None = CALE_DEM,
                 viteza_kmh: float = config.VITEZA_CURIER_KMH, oprire_s: float = config.TIMP_OPRIRE_S):
        osm_loader, self._planner, self.pachet = _incarca_pachetul()
        self.viteza_kmh = viteza_kmh
        self.oprire_s = oprire_s

        altitudine = None
        if cale_dem and Path(cale_dem).exists():
            # Fără DEM (sau fără rasterio) pantele sunt 0 și ruta ține cont doar de distanță.
            try:
                altitudine = import_module(f"{self.pachet}.elevation").dem_sampler(str(cale_dem))
            except Exception as exc:
                print(f"[Modul 2] Merg fără pante: DEM-ul nu se poate citi ({exc})")
        self.are_pante = altitudine is not None
        # Graful se construiește o singură dată (~0,6 s pentru Timișoara), nu la fiecare zonă.
        self.graf = osm_loader.build_osm_graph(str(cale_strazi), elevation=altitudine)

    def calculeaza_ruta(self, depozit: Depozit, comenzi: list[Comanda],
                        id_zona: str, factor_meteo: float) -> Ruta:
        start = (depozit.lat, depozit.lon)
        if not comenzi:
            return Ruta(id_zona, (start,), (), 0.0, 0.0)

        r = self._planner.plan_delivery(
            self.graf,
            {"nume": depozit.nume, "lat": depozit.lat, "lon": depozit.lon},
            [{"nume": c.id, "lat": c.lat, "lon": c.lon} for c in comenzi],
            weather_factor=factor_meteo,
            speed_kmh=self.viteza_kmh,
            service_min=0.0,          # timpul de oprire îl adunăm mai jos, o singură dată
            return_to_depot=True,
            method="astar",
        )

        distanta = float(r["distanta_m"])
        urcare = float(r["urcare_m"])
        # Costul modulului 2 scumpește doar urcările pe vreme rea. Interfața promite însă și
        # „timp pe traseu +X%” pe vreme rea, deci timpul de mers se înmulțește cu factorul meteo.
        durata = r["durata_deplasare_min"] * 60.0 * factor_meteo + self.oprire_s * len(comenzi)
        return Ruta(
            id_zona=id_zona,
            puncte=tuple((float(lat), float(lon)) for lat, lon in (r["coords_latlon"] or [start])),
            ordine_comenzi=tuple(str(o["nume"]) for o in r["ordine"]),
            distanta_m=distanta,
            durata_s=durata,
            urcare_m=urcare,
            panta_medie_pct=100.0 * urcare / distanta if distanta else 0.0,
        )
