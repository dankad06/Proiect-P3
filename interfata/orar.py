"""Orarul unui curier: când ajunge la fiecare oprire și unde se află la un moment dat.

Modulul 2 dă doar traseul, ordinea opririlor și durata totală. De aici se deduce restul: timpul pe drum
(durata fără opriri) se împarte proporțional cu distanța, iar la fiecare adresă curierul stă
`config.TIMP_OPRIRE_S` secunde.
"""

from __future__ import annotations

import bisect
import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import config
from .contracte import Comanda, Ruta

Punct = tuple[float, float]


def distanta_m(a: Punct, b: Punct) -> float:
    """Distanța haversine între două puncte (lat, lon)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(h))


def ora(plecare: datetime, secunde: float = 0) -> str:
    """Ora la `secunde` de la plecare, rotunjită la minut, ca să se potrivească mereu cu durata afișată."""
    return f"{plecare.replace(second=0, microsecond=0) + timedelta(minutes=round(secunde / 60)):%H:%M}"


@dataclass(frozen=True)
class Oprire:
    numar: int           # 1, 2, 3 … în ordinea livrării
    comanda: Comanda
    ajunge_s: float      # secunde de la plecarea din depozit
    pleaca_s: float
    metri: float         # distanța parcursă pe traseu până aici


class Orar:
    def __init__(self, ruta: Ruta, comenzi: dict[str, Comanda]):
        self.ruta = ruta
        self.puncte = list(ruta.puncte)
        self.cumul = [0.0]
        for a, b in zip(self.puncte, self.puncte[1:]):
            self.cumul.append(self.cumul[-1] + distanta_m(a, b))
        self.lungime = self.cumul[-1]
        self.durata_s = ruta.durata_s

        ordine = [comenzi[c] for c in ruta.ordine_comenzi if c in comenzi]
        # o oprire nu poate „mânca” tot timpul, oricât de scurtă ar fi ruta
        sta = min(config.TIMP_OPRIRE_S, 0.6 * self.durata_s / len(ordine)) if ordine else 0.0
        pe_drum = self.durata_s - sta * len(ordine)
        self.opriri: list[Oprire] = []
        for i, (c, k) in enumerate(zip(ordine, self._potriveste(ordine))):
            metri = self.cumul[k]
            ajunge = pe_drum * (metri / self.lungime if self.lungime else 0) + sta * i
            self.opriri.append(Oprire(i + 1, c, ajunge, ajunge + sta, metri))

        # repere (secundă, metri): între ele curierul merge cu viteză constantă sau stă pe loc
        self._t, self._m = [0.0], [0.0]
        for o in self.opriri:
            self._t += [o.ajunge_s, o.pleaca_s]
            self._m += [o.metri, o.metri]
        self._t.append(self.durata_s)
        self._m.append(self.lungime)

    def _potriveste(self, ordine: list[Comanda]) -> list[int]:
        """Punctul de pe traseu la care se face fiecare oprire, păstrând ordinea livrării.

        Cel mai apropiat punct, ales separat pentru fiecare comandă, greșește când traseul trece de două
        ori prin același loc. Programare dinamică: indici crescători cu suma distanțelor minimă.
        """
        if not ordine or not self.puncte:
            return []
        k = math.cos(math.radians(self.puncte[0][0]))
        cost, alegeri = [0.0] * len(self.puncte), []
        for c in ordine:
            nou, din, cel_mai_bun, de_unde = [], [], math.inf, 0
            for j, (lat, lon) in enumerate(self.puncte):
                if cost[j] < cel_mai_bun:
                    cel_mai_bun, de_unde = cost[j], j
                nou.append(cel_mai_bun + math.hypot(lat - c.lat, (lon - c.lon) * k))
                din.append(de_unde)
            cost = nou
            alegeri.append(din)
        j = min(range(len(cost)), key=cost.__getitem__)
        indici = []
        for din in reversed(alegeri):
            indici.append(j)
            j = din[j]
        return indici[::-1]

    def metri_la(self, secunda: float) -> float:
        s = max(0.0, min(self.durata_s, secunda))
        i = max(1, min(bisect.bisect_right(self._t, s), len(self._t) - 1))
        t0, t1, m0, m1 = self._t[i - 1], self._t[i], self._m[i - 1], self._m[i]
        return m0 + (m1 - m0) * ((s - t0) / (t1 - t0) if t1 > t0 else 1.0)

    def pozitie(self, secunda: float) -> Punct:
        """Unde e curierul la `secunda` de la plecare."""
        m = self.metri_la(secunda)
        i = max(1, min(bisect.bisect_right(self.cumul, m), len(self.cumul) - 1))
        if len(self.puncte) < 2:
            return self.puncte[0]
        c0, c1 = self.cumul[i - 1], self.cumul[i]
        t = (m - c0) / (c1 - c0) if c1 > c0 else 0.0
        (la0, lo0), (la1, lo1) = self.puncte[i - 1], self.puncte[i]
        return la0 + (la1 - la0) * t, lo0 + (lo1 - lo0) * t

    def altitudine_la(self, secunda: float) -> float | None:
        profil = self.ruta.profil_altitudine
        if not profil or not self.lungime:
            return None
        x = self.metri_la(secunda) / self.lungime * (len(profil) - 1)
        i = min(int(x), len(profil) - 2) if len(profil) > 1 else 0
        return profil[i] + (profil[min(i + 1, len(profil) - 1)] - profil[i]) * (x - i)
