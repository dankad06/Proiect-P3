"""PANOUL DE CONEXIUNI · aici se leagă modulele echipei de interfață.

Fiecare funcție întoarce implementarea folosită de aplicație. Acum toate întorc
placeholder-ele din `placeholder.py`. Când modulul tău e gata:

  1. scrie o clasă (în folderul tău) cu metodele din `contracte.py`;
  2. înlocuiește linia `return ...Demo()` din funcția ta cu importul clasei tale;
  3. pornește aplicația: eticheta modulului din bara laterală trece din „demo” în „conectat”.

Nu modifica fereastra sau celelalte fișiere ale interfeței pentru asta.
"""

from __future__ import annotations

from .contracte import Grupare, Rutare, SursaDate
from .placeholder import GrupareDemo, RutareDemo, SursaDemo


def sursa_date() -> SursaDate:
    """Modulul 1 · baza_date/ — depozite, comenzi, interogări de proximitate (PostGIS)."""
    # from baza_date.interogare import SursaPostGIS
    # return SursaPostGIS()
    return SursaDemo()


def rutare() -> Rutare:
    """Modulul 2 · grafuri/ — graful stradal NetworkX și A* cu cost mixt."""
    # from grafuri.rutare import RutareAStar
    # return RutareAStar()
    return RutareDemo()


def grupare() -> Grupare:
    """Modulul 3 · ml/ — clustering K-Means / DBSCAN pe adresele de livrare."""
    # from ml.clustering import GrupareKMeans
    # return GrupareKMeans()
    return GrupareDemo()


def este_demo(implementare: object) -> bool:
    return bool(getattr(implementare, "ESTE_DEMO", False))
