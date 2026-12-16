"""Modulul 3: gruparea comenzilor pe zone (cate una pentru fiecare curier) cu K-Means."""
import math

import numpy as np
from sklearn.cluster import KMeans

from interfata.contracte import Comanda, Zona


class GrupareKMeans:
    def grupeaza(self, comenzi: list[Comanda], nr_curieri: int) -> list[Zona]:
        if not comenzi:
            return []

        # Transformam (lat, lon) in metri aproximativi, ca distantele sa fie corecte
        lat0 = math.radians(sum(c.lat for c in comenzi) / len(comenzi))
        puncte = np.array([
            (c.lon * 111_320 * math.cos(lat0), c.lat * 111_320) for c in comenzi
        ])

        # Nu putem avea mai multe zone decat adrese diferite
        k = max(1, min(nr_curieri, len(np.unique(puncte, axis=0))))
        etichete = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(puncte)

        grupuri: dict[int, list[str]] = {}
        for comanda, eticheta in zip(comenzi, etichete):
            grupuri.setdefault(int(eticheta), []).append(comanda.id)

        return [
            Zona(id=chr(ord("A") + i), id_comenzi=tuple(ids))
            for i, ids in enumerate(grupuri.values())
        ]