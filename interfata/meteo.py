"""Modulul 4 · vremea curentă din Open-Meteo și factorul de penalizare pentru rutare."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

from . import config
from .contracte import Meteo

# Codurile WMO folosite de Open-Meteo, grupate pe ce contează pentru un biciclist.
_DESCRIERI = [
    ((0,), "Senin", "senin"),
    ((1, 2), "Parțial înnorat", "partial"),
    ((3,), "Înnorat", "noros"),
    ((45, 48), "Ceață", "noros"),
    ((51, 53, 55, 56, 57), "Burniță", "ploaie"),
    ((61, 63, 65, 66, 67, 80, 81, 82), "Ploaie", "ploaie"),
    ((71, 73, 75, 77, 85, 86), "Ninsoare", "ninsoare"),
    ((95, 96, 99), "Furtună", "furtuna"),
]

# Penalizări de timp pe traseu (multiplicatori). De stabilit împreună cu modulul 2.
PENALIZARI = {"senin": 1.0, "partial": 1.0, "noros": 1.0, "ploaie": 1.2, "ninsoare": 1.45, "furtuna": 1.6}
PRAG_VANT_KMH = 25
PENALIZARE_VANT = 0.1


def categorie(cod: int) -> tuple[str, str]:
    for coduri, text, tip in _DESCRIERI:
        if cod in coduri:
            return text, tip
    return "Necunoscut", "noros"


def factor_penalizare(cod: int, vant_kmh: float) -> float:
    factor = PENALIZARI[categorie(cod)[1]]
    if vant_kmh >= PRAG_VANT_KMH:
        factor += PENALIZARE_VANT
    return round(factor, 2)


def vreme_curenta(lat: float, lon: float) -> Meteo:
    """Cere vremea curentă. Ridică OSError/ValueError dacă API-ul nu răspunde."""
    parametri = urllib.parse.urlencode({
        "latitude": f"{lat:.4f}",
        "longitude": f"{lon:.4f}",
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    })
    with urllib.request.urlopen(f"{config.URL_OPEN_METEO}?{parametri}", timeout=config.TIMEOUT_METEO_S) as raspuns:
        curent = json.load(raspuns)["current"]
    cod = int(curent["weather_code"])
    vant = float(curent["wind_speed_10m"])
    return Meteo(
        temperatura_c=float(curent["temperature_2m"]),
        vant_kmh=vant,
        umiditate_pct=float(curent["relative_humidity_2m"]),
        precipitatii_mm=float(curent["precipitation"]),
        cod_vreme=cod,
        descriere=categorie(cod)[0],
        factor_penalizare=factor_penalizare(cod, vant),
    )
