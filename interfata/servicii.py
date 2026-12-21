"""PANOUL DE CONEXIUNI · aici se leagă modulele echipei de interfață.

Fiecare funcție întoarce implementarea folosită de aplicație: `SursaPostGIS` din
`baza_date/sursa_postgis.py`, `RutareAStar` din `grafuri/rutare.py` și `GrupareKMeans` din
`ml/clustering.py`. Dacă un modul nu merge (lipsește o bibliotecă, baza nu răspunde), aplicația
folosește placeholder-ul din `placeholder.py` și scrie motivul în consolă.
Când modulul tău e gata:

  1. scrie o clasă (în folderul tău) cu metodele din `contracte.py`;
  2. înlocuiește linia `return ...Demo()` din funcția ta cu importul clasei tale;
  3. pornește aplicația: butonul „Module” (stânga sus) arată modulul tău „conectat”, nu „date demo”.

Nu modifica fereastra sau celelalte fișiere ale interfeței pentru asta.
"""

from __future__ import annotations

import sys

from .contracte import Grupare, Rutare, SursaDate
from .placeholder import GrupareDemo, RutareDemo, SursaDemo


def sursa_date() -> SursaDate:
    """Modulul 1 · baza_date/ — depozite, comenzi, interogări de proximitate (PostGIS).

    Încearcă baza de date reală. Dacă modulul nu e gata, lipsește psycopg2, PostgreSQL
    nu răspunde sau baza e goală, aplicația merge mai departe pe datele demo.
    """
    try:
        from baza_date.sursa_postgis import SursaPostGIS
        sursa = SursaPostGIS()
        if not sursa.depozite():
            raise RuntimeError("baza de date nu are depozite; rulează: python -m baza_date.initializare_db")
        return sursa
    except Exception as exc:
        print(f"[Modul 1] Folosesc datele demo ({type(exc).__name__}: {exc})", file=sys.stderr)
        return SursaDemo()


def rutare() -> Rutare:
    """Modulul 2 · grafuri/ — graful stradal NetworkX și A* cu cost mixt.

    Folosește `RutareAStar` din `grafuri/rutare.py` dacă pachetul de rutare se importă complet
    (și e instalat networkx). Altfel aplicația merge mai departe cu rutarea demo.
    """
    try:
        from grafuri.rutare import RutareAStar
        return RutareAStar()
    except Exception as exc:
        print(f"[Modul 2] Folosesc rutarea demo ({type(exc).__name__}: {exc})", file=sys.stderr)
        return RutareDemo()


def grupare() -> Grupare:
    """Modulul 3 · ml/ — clustering K-Means / DBSCAN pe adresele de livrare.

    Folosește `GrupareKMeans` din `ml/clustering.py`. Dacă modulul nu se poate importa
    (de exemplu lipsește scikit-learn), aplicația merge mai departe cu gruparea demo.
    """
    try:
        from ml.clustering import GrupareKMeans
        return GrupareKMeans()
    except Exception as exc:
        print(f"[Modul 3] Folosesc gruparea demo ({type(exc).__name__}: {exc})", file=sys.stderr)
        return GrupareDemo()


def este_demo(implementare: object) -> bool:
    return bool(getattr(implementare, "ESTE_DEMO", False))
