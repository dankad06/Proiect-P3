"""Contractele dintre interfață (modulul 4) și modulele echipei.

Acesta este singurul fișier pe care trebuie să-l citiți ca să vă legați de meniu.
Fiecare modul livrează un obiect care respectă unul dintre protocoalele de mai jos
(nu e nevoie să moșteniți clasa, contează doar să aveți metodele cu aceleași nume).

Coordonatele sunt mereu în WGS84 (EPSG:4326), în ordinea (lat, lon).
Distanțele sunt în metri, duratele în secunde, altitudinile în metri.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


# --------------------------------------------------------------------------- date


@dataclass(frozen=True)
class Depozit:
    id: str
    nume: str
    lat: float
    lon: float
    adresa: str = ""


@dataclass(frozen=True)
class Comanda:
    id: str
    destinatie: str          # adresa afișată în tabel
    lat: float
    lon: float
    id_depozit: str
    stare: str = "neplanificata"   # neplanificata | alocata | in_traseu | livrata


@dataclass(frozen=True)
class Zona:
    """Un grup de comenzi livrate de același curier (rezultatul modulului 3)."""
    id: str                  # ex. "A", "B", "C"
    id_comenzi: tuple[str, ...]


@dataclass(frozen=True)
class Ruta:
    """Rezultatul modulului 2 pentru O zonă (un curier)."""
    id_zona: str
    puncte: tuple[tuple[float, float], ...]     # polilinia completă (lat, lon), de la depozit înapoi la depozit
    ordine_comenzi: tuple[str, ...]             # ID-urile comenzilor în ordinea livrării
    distanta_m: float
    durata_s: float                             # include deja penalizarea meteo
    urcare_m: float = 0.0                       # suma diferențelor pozitive de altitudine
    panta_medie_pct: float = 0.0
    profil_altitudine: tuple[float, ...] = ()   # altitudini eșantionate de-a lungul rutei (opțional)


@dataclass(frozen=True)
class Meteo:
    temperatura_c: float
    vant_kmh: float
    umiditate_pct: float
    precipitatii_mm: float
    cod_vreme: int           # codul WMO întors de Open-Meteo
    descriere: str
    factor_penalizare: float  # 1.0 = vreme bună; 1.25 = +25% timp pe traseu
    sursa: str = "Open-Meteo"


@dataclass
class Planificare:
    """Tot ce afișează ecranul principal pentru un depozit. Construită de interfață."""
    depozit: Depozit
    comenzi: list[Comanda]
    zone: list[Zona] = field(default_factory=list)
    rute: dict[str, Ruta] = field(default_factory=dict)   # id_zona -> Ruta
    meteo: Meteo | None = None

    def zona_comenzii(self, id_comanda: str) -> str | None:
        for zona in self.zone:
            if id_comanda in zona.id_comenzi:
                return zona.id
        return None


# ---------------------------------------------------------------------- protocoale


@runtime_checkable
class SursaDate(Protocol):
    """Modulul 1 · baza_date/ (PostGIS)."""

    def depozite(self) -> list[Depozit]:
        """Toate depozitele active."""
        ...

    def comenzi(self, id_depozit: str) -> list[Comanda]:
        """Comenzile alocate unui depozit. O listă goală este un rezultat valid."""
        ...

    def depozit_cel_mai_apropiat(self, lat: float, lon: float) -> Depozit | None:
        """Interogare de proximitate (ST_Distance / operatorul <-> pe index GIST)."""
        ...


@runtime_checkable
class Grupare(Protocol):
    """Modulul 3 · ml/ (K-Means sau DBSCAN)."""

    def grupeaza(self, comenzi: list[Comanda], nr_curieri: int) -> list[Zona]:
        """Împarte comenzile în zone. Fiecare comandă apare în exact o zonă."""
        ...


@runtime_checkable
class Rutare(Protocol):
    """Modulul 2 · grafuri/ (NetworkX + A*) împreună cu panta din modulul 3 (DEM)."""

    def calculeaza_ruta(self, depozit: Depozit, comenzi: list[Comanda],
                        id_zona: str, factor_meteo: float) -> Ruta:
        """Ruta optimă care pleacă din depozit, trece prin toate comenzile și revine.

        Cost = distanță + pantă teren + factor meteo. `factor_meteo` vine din
        modulul 4 (Open-Meteo): 1.0 = vreme bună, >1 = ploaie / ninsoare / vânt.
        """
        ...
