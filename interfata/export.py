"""Modulul 4 · formatarea numerelor și exportul fișei de livrare.

Fișa are două forme: PDF, de tipărit (`fisa_pdf.py`), și HTML, de folosit pe telefon (`fisa_html.py`).
Amândouă pornesc de la aceleași date, pregătite în `fisa.py`.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .contracte import Planificare


def format_durata(secunde: float) -> str:
    minute = round(secunde / 60)
    return f"{minute // 60} h {minute % 60:02d} min" if minute >= 60 else f"{minute} min"


def format_km(metri: float) -> str:
    return f"{metri / 1000:.1f} km".replace(".", ",")


def format_nr(valoare: float, zecimale: int = 1) -> str:
    """Număr cu virgulă zecimală, ca în română (0,4 · 1,25)."""
    return f"{valoare:.{zecimale}f}".replace(".", ",")


def cu_numar(n: int, singular: str, plural: str) -> str:
    """„1 comandă”, „8 comenzi”, „29 de comenzi”."""
    if n == 1:
        return f"1 {singular}"
    return f"{n} de {plural}" if n and (n % 100 == 0 or n % 100 >= 20) else f"{n} {plural}"


def adresa_scurta(adresa: str) -> str:
    """„Bulevardul Take Ionescu” → „Bd. Take Ionescu”, ca adresele să încapă în liste."""
    for lung, scurt in (("Bulevardul ", "Bd. "), ("Strada ", "Str. "), ("Splaiul ", "Spl. "), ("Aleea ", "Al. ")):
        adresa = adresa.replace(lung, scurt)
    return adresa


def format_distanta(metri: float) -> str:
    return f"{metri:.0f} m" if metri < 1000 else format_km(metri)


def salveaza(plan: Planificare, cale: str | Path, plecare: datetime | None = None) -> Path:
    """Salvează fișa. Formatul se alege după extensie: .pdf sau .html. Fără `plecare`, orele pornesc de acum."""
    from . import fisa, fisa_html, fisa_pdf      # aici, fiindcă și ele folosesc formatările de mai sus

    cale = Path(cale)
    date = fisa.pregateste(plan, plecare or datetime.now())
    if cale.suffix.lower() == ".pdf":
        fisa_pdf.scrie(date, cale)
    else:
        cale.write_text(fisa_html.scrie(date), encoding="utf-8")
    return cale
