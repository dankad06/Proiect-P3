"""Funcția de cost/impedanță: Distanță x Pantă x Meteo.

    cost = lungime_m * (1 + k * pantă_urcare_%) * weather_factor

- Doar URCAREA penalizează (panta negativă se ignoră), deci cost >= lungime.
- weather_factor >= 1 (1.0 senin, 1.3 ploaie, 1.6 ninsoare).
Cât timp cost >= lungime, euristica euclidiană din A* rămâne admisibilă
(nu supraestimează), deci A* găsește ruta optimă.
"""
from __future__ import annotations

DEFAULT_K = 0.15          # +15% cost pentru fiecare 1% pantă de urcare
MAX_SLOPE_PCT = 25.0      # limită pentru valori aberante din DEM


def edge_cost(attrs: dict, weather_factor: float = 1.0, k: float = DEFAULT_K,
              max_slope_pct: float = MAX_SLOPE_PCT) -> float:
    """Costul unei muchii (dict de atribute: length, slope_pct)."""
    slope = attrs.get("slope_pct") or 0.0
    slope_pen = 1.0 + k * min(max(slope, 0.0), max_slope_pct)
    return attrs["length"] * slope_pen * max(weather_factor, 1.0)


def make_weight(weather_factor: float = 1.0, k: float = DEFAULT_K):
    """Returnează funcția `weight(u, v, d)` cerută de NetworkX.

    Într-un MultiDiGraph, `d` este dicționarul muchiilor paralele
    ({cheie: atribute}); se alege cea mai ieftină.
    """
    def weight(u, v, d):
        if "length" in d:                      # graf simplu
            return edge_cost(d, weather_factor, k)
        return min(edge_cost(a, weather_factor, k) for a in d.values())
    return weight


def weather_code_to_factor(wmo_code: int) -> float:
    """Convertește codul WMO din Open-Meteo (weather_code) într-un factor de cost.

    Util pentru colegul de la Modulul 4; ajustați valorile după nevoie.
    """
    if wmo_code in (71, 73, 75, 77, 85, 86):        # ninsoare
        return 1.6
    if wmo_code in (95, 96, 99):                    # furtună
        return 1.5
    if wmo_code in (61, 63, 65, 66, 67, 80, 81, 82):  # ploaie
        return 1.3
    if wmo_code in (51, 53, 55, 56, 57):            # burniță
        return 1.15
    if wmo_code in (45, 48):                        # ceață
        return 1.1
    return 1.0                                      # senin / noros
