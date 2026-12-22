"""Descarcă străzile Timișoarei pentru fundalul hărții și le salvează în `assets/strazi_timisoara.json.gz`.

    python -m interfata.actualizeaza_strazi

Se rulează doar când vrem străzi mai noi; aplicația citește fișierul gata salvat și merge offline.
`baza_date/cache_osm.json` (modulul 1) acoperă numai centrul, cât îi trebuie rutării. Aici luăm tot orașul,
dar păstrăm strict ce se desenează: tipul drumului, numele și forma. Rutele nu folosesc acest fișier.
"""

from __future__ import annotations

import gzip
import json
import math
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from . import config

ZONA = (45.685, 21.130, 45.815, 21.325)       # lat_min, lon_min, lat_max, lon_max: orașul și marginile lui
SERVER = "https://overpass-api.de/api/interpreter"
INCERCARI = 14
ZILE_PASTRATE = 7                             # cât timp mai e bună o bucată descărcată la o rulare întreruptă
# Trotuarele și trecerile de pietoni sunt linii paralele cu strada: ar dubla fiecare stradă.
INTEROGARE = """[out:json][timeout:110];
( way["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$"]({z});
  way["highway"~"^(residential|living_street|unclassified|road|pedestrian|service|cycleway|construction)$"]({z});
  way["highway"~"^(footway|path)$"]["footway"!~"sidewalk|crossing"]({z}); );
out tags geom;"""
TOLERANTA_M = 0.7


def _cere(zona: tuple) -> list[dict]:
    # bucățile primite se țin în folderul temporar: dacă serverul cade la jumătate, reluăm de acolo
    salvat = Path(tempfile.gettempdir()) / f"ecoroute_strazi_{'_'.join(f'{v:.4f}' for v in zona)}.json"
    if salvat.exists() and time.time() - salvat.stat().st_mtime < ZILE_PASTRATE * 86_400:
        return json.loads(salvat.read_text(encoding="utf-8"))
    corp = urllib.parse.urlencode({"data": INTEROGARE.replace("{z}", ",".join(f"{v:.4f}" for v in zona))}).encode()
    for incercare in range(INCERCARI):
        try:
            cerere = urllib.request.Request(SERVER, data=corp, headers={"User-Agent": "harta-strazi/1.0", "Accept": "*/*"})
            with urllib.request.urlopen(cerere, timeout=120) as raspuns:
                rezultat = json.loads(raspuns.read())
            if rezultat.get("remark"):               # Overpass anunță aici că a tăiat răspunsul
                raise RuntimeError(rezultat["remark"])
            salvat.write_text(json.dumps(rezultat["elements"]), encoding="utf-8")
            return rezultat["elements"]
        except Exception as exc:
            pauza = min(60, 5 * 2 ** incercare)      # serverul e public și des plin: cere pauze tot mai lungi
            print(f"  {type(exc).__name__}: {exc}; reiau peste {pauza} s")
            time.sleep(pauza)
    raise SystemExit("Overpass e prea încărcat acum. Rulează din nou peste câteva minute; reia de unde a rămas.")


def descarca() -> list[dict]:
    """Pe bucăți, fiindcă serverele publice refuză des cererile mari. O stradă aflată în două bucăți intră o dată."""
    lat0, lon0, lat1, lon1 = ZONA
    n, gasite = 3, {}
    for i in range(n):
        for j in range(n):
            bucata = (lat0 + (lat1 - lat0) * i / n, lon0 + (lon1 - lon0) * j / n,
                      lat0 + (lat1 - lat0) * (i + 1) / n, lon0 + (lon1 - lon0) * (j + 1) / n)
            gasite.update({el["id"]: el for el in _cere(bucata)})
            print(f"Bucata {i * n + j + 1} din {n * n}: {len(gasite)} străzi până acum")
    return list(gasite.values())


def simplifica(puncte: list[tuple[float, float]], toleranta: float) -> list[tuple[float, float]]:
    """Douglas-Peucker: scoate punctele care schimbă forma cu mai puțin de `toleranta` metri."""
    k = 111_320 * math.cos(math.radians(config.CENTRU_HARTA[0]))
    xy = [(lon * k, lat * 110_574) for lat, lon in puncte]
    pastrat = {0, len(xy) - 1}
    stiva = [(0, len(xy) - 1)]
    while stiva:
        i, j = stiva.pop()
        (ax, ay), (bx, by) = xy[i], xy[j]
        lung = math.hypot(bx - ax, by - ay)
        departe, unde = 0.0, None
        for m in range(i + 1, j):
            x, y = xy[m]
            d = abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / lung if lung else math.hypot(x - ax, y - ay)
            if d > departe:
                departe, unde = d, m
        if unde is not None and departe > toleranta:
            pastrat.add(unde)
            stiva += [(i, unde), (unde, j)]
    return [puncte[i] for i in sorted(pastrat)]


def impacheteaza(elemente: list[dict]) -> dict:
    """[tip, nume, [lat0, lon0, dlat, dlon, ...]] cu coordonatele în milionimi de grad, ca diferențe."""
    strazi = []
    for el in sorted(elemente, key=lambda e: e["id"]):
        et, geometrie = el.get("tags", {}), el.get("geometry") or []
        if len(geometrie) < 2 or et.get("area") == "yes" or et.get("tunnel") == "building_passage":
            continue
        linie = simplifica([(g["lat"], g["lon"]) for g in geometrie], TOLERANTA_M)
        coduri, inainte = [], (0, 0)
        for lat, lon in linie:
            acum = round(lat * 1e6), round(lon * 1e6)
            coduri += [acum[0] - inainte[0], acum[1] - inainte[1]]
            inainte = acum
        strazi.append([et["highway"], et.get("name", ""), coduri])
    return {"sursa": "© OpenStreetMap contributors, licența ODbL", "descarcat": date.today().isoformat(),
            "zona": ZONA, "strazi": strazi}


def main() -> int:
    date_harta = impacheteaza(descarca())
    if len(date_harta["strazi"]) < 5000:
        print(f"Doar {len(date_harta['strazi'])} străzi: răspuns incomplet, păstrez fișierul vechi.")
        return 1
    text = json.dumps(date_harta, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    config.STRAZI.write_bytes(gzip.compress(text, 9, mtime=0))
    print(f"{len(date_harta['strazi'])} străzi în {config.STRAZI.name}, {config.STRAZI.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
