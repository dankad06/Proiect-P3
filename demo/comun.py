"""Ce folosesc toate scripturile de demo: datele (din PostGIS sau demo) și deschiderea hărților."""
from __future__ import annotations

import sys
import webbrowser
from pathlib import Path

RADACINA = Path(__file__).resolve().parent.parent
IESIRE = Path(__file__).resolve().parent / "rezultate"     # hărțile HTML generate de demo

if str(RADACINA) not in sys.path:
    sys.path.insert(0, str(RADACINA))

if hasattr(sys.stdout, "reconfigure"):          # diacriticele în consola Windows
    sys.stdout.reconfigure(encoding="utf-8")


def titlu(text: str):
    print("\n" + "=" * 70 + f"\n  {text}\n" + "=" * 70)


def date_livrare():
    """(sursa, depozit, comenzi) din PostGIS dacă baza răspunde, altfel din datele demo."""
    try:
        from baza_date.sursa_postgis import SursaPostGIS
        sursa = SursaPostGIS()
        depozite = sursa.depozite()
        if not depozite:
            raise RuntimeError("baza nu are depozite (rulează: python -m baza_date.initializare_db)")
        eticheta = "PostGIS (date reale)"
    except Exception as exc:
        from interfata.placeholder import SursaDemo
        print(f"[!] PostGIS indisponibil, folosesc datele demo: {exc}")
        sursa, eticheta = SursaDemo(), "date demo"
        depozite = sursa.depozite()
    # depozitul cu cele mai multe comenzi
    depozit = max(depozite, key=lambda d: len(sursa.comenzi(d.id)))
    return sursa, depozit, sursa.comenzi(depozit.id), eticheta


def deschide(cale: Path, deschide_in_browser: bool = True):
    print(f"\nHarta: {cale}")
    if deschide_in_browser and "--fara-browser" not in sys.argv:
        webbrowser.open(cale.as_uri())
