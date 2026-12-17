"""Punctul de intrare pentru .exe (PyInstaller nu poate porni direct `python -m interfata`).

`EcoRoute Dispatcher.exe --verifica` nu deschide fereastra: încarcă modulele echipei, rulează o
grupare și o rută pe comenzile primului depozit și scrie rezultatul în jurnal. Util când aplicația
instalată pare să nu folosească datele reale sau rutarea.
"""

import os
import sys
import traceback
from pathlib import Path


def _jurnal():
    """Aplicația de fereastră nu are consolă: mesajele modulelor (ce e conectat, de ce o bază de date
    nu răspunde) merg în %LOCALAPPDATA%\\EcoRoute Dispatcher\\jurnal.txt, rescris la fiecare pornire."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    folder = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "EcoRoute Dispatcher"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        fisier = open(folder / "jurnal.txt", "w", encoding="utf-8", buffering=1)
    except OSError:
        return
    sys.stdout = sys.stdout or fisier
    sys.stderr = sys.stderr or fisier


def verifica() -> int:
    from interfata import servicii

    try:
        sursa, grupare, rutare = servicii.sursa_date(), servicii.grupare(), servicii.rutare()
        for nume, impl in (("Modul 1", sursa), ("Modul 2", rutare), ("Modul 3", grupare)):
            print(f"[verificare] {nume}: {'demo' if servicii.este_demo(impl) else 'conectat'} ({type(impl).__name__})")
        print(f"[verificare] Modul 2: pante din DEM = {getattr(rutare, 'are_pante', '-')}")
        depozit = sursa.depozite()[0]
        comenzi = sursa.comenzi(depozit.id)
        zone = grupare.grupeaza(comenzi, 3)
        print(f"[verificare] {depozit.nume}: {len(comenzi)} comenzi -> {len(zone)} zone")
        dupa_id = {c.id: c for c in comenzi}
        for z in zone:
            r = rutare.calculeaza_ruta(depozit, [dupa_id[i] for i in z.id_comenzi], z.id, 1.0)
            print(f"[verificare] zona {z.id}: {len(r.ordine_comenzi)} opriri, {r.distanta_m / 1000:.1f} km, "
                  f"{r.durata_s / 60:.0f} min, urcare {r.urcare_m:.0f} m, {len(r.puncte)} puncte, "
                  f"profil {len(r.profil_altitudine)} valori")
        print("[verificare] gata")
        return 0
    except Exception:
        traceback.print_exc()
        return 1


_jurnal()

from interfata.__main__ import main  # noqa: E402  (după jurnal, ca să prindă și mesajele de la import)

if __name__ == "__main__":
    sys.exit(verifica() if "--verifica" in sys.argv else main())
