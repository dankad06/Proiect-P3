"""Urcarea totală, fără zgomotul DEM-ului.

DEM-ul are erori de 1-3 m. Dacă adunăm toate micile creșteri dintre puncte consecutive,
într-un oraș plat obținem zeci de metri de urcare inexistentă. Regula folosită aici:

    o urcare se numără doar după ce altitudinea a crescut cu cel puțin `threshold_m`
    (implicit 3 m) față de ultimul punct cel mai de jos.

Odată pornită urcarea, se adaugă orice creștere peste cel mai înalt punct atins; o
coborâre mai mică de `threshold_m` din vârf se ignoră, iar una de cel puțin `threshold_m`
încheie urcarea și fixează un nou "punct cel mai de jos".
"""
from __future__ import annotations

import math

ASCENT_THRESHOLD_M = 3.0


def ascent_with_threshold(elevations, threshold_m: float = ASCENT_THRESHOLD_M) -> float:
    vals = [float(e) for e in elevations if e is not None and math.isfinite(float(e))]
    if len(vals) < 2:
        return 0.0
    low = peak = vals[0]
    rising = False
    ascent = 0.0
    for e in vals[1:]:
        if not rising:
            if e < low:
                low = e
            elif e - low >= threshold_m:
                rising = True
                ascent += e - low
                peak = e
        else:
            if e > peak:
                ascent += e - peak
                peak = e
            elif peak - e >= threshold_m:
                rising = False
                low = e
    return ascent
