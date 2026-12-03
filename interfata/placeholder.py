"""Implementări DEMO pentru modulele 1, 2 și 3.

Țin locul modulelor colegilor până când acestea sunt gata, ca interfața să poată
fi testată cap-coadă. NU conțin logica reală: datele sunt generate determinist,
gruparea e pe sectoare unghiulare, iar „ruta” e linie dreaptă între puncte
(vecinul cel mai apropiat). Când un modul real e gata, se schimbă o singură linie
în `servicii.py` — fișierul acesta rămâne neatins.
"""

from __future__ import annotations

import math
import random

from . import config
from .contracte import Comanda, Depozit, Ruta, Zona

ESTE_DEMO = True

# Străzi reale din Timișoara (aceeași zonă ca rețeaua OSM din baza_date/cache_osm.json).
_STRAZI = [
    "Bd. 16 Decembrie 1989", "Bd. Liviu Rebreanu", "Bd. Republicii", "Str. Gheorghe Lazăr",
    "Bd. Ion C. Brătianu", "Calea Martirilor 1989", "Bd. Cetății", "Str. Arieș", "Calea Torontalului",
    "Calea Aradului", "Bd. Vasile Pârvan", "Calea Sever Bocu", "Bd. Take Ionescu", "Str. Ciprian Porumbescu",
    "Bd. Revoluției din 1989", "Str. Michelangelo", "Bd. Mihai Viteazu", "Str. Paris", "Str. Oituz",
    "Calea Șagului",
]


def _distanta_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distanța haversine între două puncte (lat, lon)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


class SursaDemo:
    """Placeholder pentru modulul 1 (baza_date/)."""

    ESTE_DEMO = True

    def __init__(self, seed: int = 7):
        # Aceleași depozite ca datele de test din baza_date/initializare_db.py.
        self._depozite = [
            Depozit("D1", "Depozit Centru", 45.7537, 21.2257, "Bd. Revoluției din 1989"),
            Depozit("D2", "Depozit Nord (Iulius)", 45.7663, 21.2289, "Piața Consiliul Europei"),
            Depozit("D3", "Depozit Sud (Șagului)", 45.7350, 21.2095, "Calea Șagului"),
        ]
        rnd = random.Random(seed)
        stari = ["alocata"] * 6 + ["in_traseu"] * 2 + ["neplanificata"] * 2
        self._comenzi: dict[str, list[Comanda]] = {}
        numar = 1040
        for depozit, cate in zip(self._depozite, (19, 12, 0)):  # D3 fără comenzi: caz de test
            lista = []
            for _ in range(cate):
                numar += 1
                unghi = rnd.uniform(0, 2 * math.pi)
                raza = rnd.uniform(0.003, 0.014)   # ~0,3–1,5 km, ca punctele să rămână în zona rețelei OSM
                lista.append(Comanda(
                    id=f"EC-{numar}",
                    destinatie=f"{rnd.choice(_STRAZI)} {rnd.randint(1, 120)}",
                    lat=depozit.lat + raza * math.sin(unghi) * 0.7,
                    lon=depozit.lon + raza * math.cos(unghi),
                    id_depozit=depozit.id,
                    stare=rnd.choice(stari),
                ))
            self._comenzi[depozit.id] = lista

    def depozite(self) -> list[Depozit]:
        return list(self._depozite)

    def comenzi(self, id_depozit: str) -> list[Comanda]:
        return list(self._comenzi.get(id_depozit, []))

    def depozit_cel_mai_apropiat(self, lat: float, lon: float) -> Depozit | None:
        return min(self._depozite, key=lambda d: _distanta_m((lat, lon), (d.lat, d.lon)), default=None)


class GrupareDemo:
    """Placeholder pentru modulul 3 (ml/): împarte comenzile pe sectoare unghiulare în jurul centrului lor."""

    ESTE_DEMO = True

    def grupeaza(self, comenzi: list[Comanda], nr_curieri: int) -> list[Zona]:
        if not comenzi:
            return []
        nr = max(1, min(nr_curieri, len(comenzi)))
        clat = sum(c.lat for c in comenzi) / len(comenzi)
        clon = sum(c.lon for c in comenzi) / len(comenzi)
        sortate = sorted(comenzi, key=lambda c: math.atan2(c.lat - clat, c.lon - clon))
        marime = math.ceil(len(sortate) / nr)
        return [Zona(chr(ord("A") + i), tuple(c.id for c in sortate[i * marime:(i + 1) * marime]))
                for i in range(nr) if sortate[i * marime:(i + 1) * marime]]


class RutareDemo:
    """Placeholder pentru modulul 2 (grafuri/): vecinul cel mai apropiat, în linie dreaptă, cu relief inventat."""

    ESTE_DEMO = True

    def calculeaza_ruta(self, depozit: Depozit, comenzi: list[Comanda],
                        id_zona: str, factor_meteo: float) -> Ruta:
        ramase = list(comenzi)
        curent = (depozit.lat, depozit.lon)
        ordine, puncte = [], [curent]
        while ramase:
            urm = min(ramase, key=lambda c: _distanta_m(curent, (c.lat, c.lon)))
            ramase.remove(urm)
            ordine.append(urm.id)
            curent = (urm.lat, urm.lon)
            puncte.append(curent)
        puncte.append((depozit.lat, depozit.lon))

        distanta = sum(_distanta_m(a, b) for a, b in zip(puncte, puncte[1:]))
        rnd = random.Random(id_zona)
        profil = [90.0]   # Timișoara e aproape plată, în jur de 90 m altitudine
        for _ in range(40):
            profil.append(max(86.0, profil[-1] + rnd.uniform(-0.6, 0.8)))
        urcare = sum(max(0.0, b - a) for a, b in zip(profil, profil[1:]))
        viteza = config.VITEZA_CURIER_KMH / 3.6
        durata = (distanta / viteza + len(ordine) * config.TIMP_OPRIRE_S) * factor_meteo
        return Ruta(
            id_zona=id_zona,
            puncte=tuple(puncte),
            ordine_comenzi=tuple(ordine),
            distanta_m=distanta,
            durata_s=durata,
            urcare_m=urcare,
            panta_medie_pct=100 * urcare / distanta if distanta else 0.0,
            profil_altitudine=tuple(profil),
        )
