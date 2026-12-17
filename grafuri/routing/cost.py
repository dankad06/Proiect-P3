"""Funcția de cost: drum scurt, cât mai puține urcări, iar pe vreme rea urcările costă mai mult.

    cost = lungime_m * (1 + k * weather_factor * urcare_%)

- urcare_% = panta pozitivă a segmentului pe sensul de mers (coborârea nu penalizează);
- weather_factor >= 1 înmulțește DOAR penalizarea de urcare:
  1.0 senin, 1.5 ploaie, 2.0 ninsoare (vezi WEATHER_WORDS).
Cât timp cost >= lungime, euristica euclidiană din A* rămâne admisibilă.
"""
from __future__ import annotations

DEFAULT_K = 0.15          # +15% cost pentru fiecare 1% pantă de urcare (pe vreme bună)
MAX_SLOPE_PCT = 10.0      # pantă limitată la ±10% (regula Modulului 3)

WEATHER_WORDS = {
    "senin": 1.0, "noros": 1.0, "ceata": 1.1, "burnita": 1.3,
    "ploaie": 1.5, "furtuna": 1.8, "ninsoare": 2.0,
}


def edge_cost(attrs: dict, weather_factor: float = 1.0, k: float = DEFAULT_K,
              max_slope_pct: float = MAX_SLOPE_PCT) -> float:
    """Costul unei muchii (dict de atribute: length, slope_pct)."""
    slope = attrs.get("slope_pct") or 0.0
    uphill = min(max(slope, 0.0), max_slope_pct)
    return attrs["length"] * (1.0 + k * max(weather_factor, 1.0) * uphill)


def make_weight(weather_factor: float = 1.0, k: float = DEFAULT_K):
    """Funcția `weight(u, v, d)` cerută de NetworkX (alege muchia paralelă cea mai ieftină)."""
    def weight(u, v, d):
        if "length" in d:                      # graf simplu
            return edge_cost(d, weather_factor, k)
        return min(edge_cost(a, weather_factor, k) for a in d.values())
    return weight


def parse_weather(value) -> float:
    """Acceptă un număr (1.5) sau un cuvânt: senin, ceata, burnita, ploaie, furtuna, ninsoare."""
    if isinstance(value, (int, float)):
        return max(1.0, float(value))
    s = str(value).strip().lower()
    for a, b in (("ă", "a"), ("â", "a"), ("î", "i"), ("ș", "s"), ("ş", "s"), ("ț", "t"), ("ţ", "t")):
        s = s.replace(a, b)
    if s in WEATHER_WORDS:
        return WEATHER_WORDS[s]
    try:
        return max(1.0, float(s))
    except ValueError:
        raise ValueError(f"Vreme necunoscută: {value!r}. Folosiți un număr sau unul din: "
                         f"{', '.join(WEATHER_WORDS)}") from None


def weather_code_to_factor(wmo_code: int) -> float:
    """Codul WMO din Open-Meteo (weather_code) -> weather_factor (pentru Modulul 4)."""
    if wmo_code in (71, 73, 75, 77, 85, 86):
        return WEATHER_WORDS["ninsoare"]
    if wmo_code in (95, 96, 99):
        return WEATHER_WORDS["furtuna"]
    if wmo_code in (61, 63, 65, 66, 67, 80, 81, 82):
        return WEATHER_WORDS["ploaie"]
    if wmo_code in (51, 53, 55, 56, 57):
        return WEATHER_WORDS["burnita"]
    if wmo_code in (45, 48):
        return WEATHER_WORDS["ceata"]
    return 1.0
