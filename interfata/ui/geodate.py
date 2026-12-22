"""Datele de fundal ale hărții: străzile OSM ale întregului oraș și curbele de nivel (DEM-ul modulului 3).

Străzile vin din `assets/strazi_timisoara.json.gz` (vezi `actualizeaza_strazi.py`). Dacă fișierul lipsește,
se folosește cache-ul modulului 1, care acoperă doar centrul.

Totul e în coordonate „plane”: metri Web Mercator împărțiți la factorul de scară al Timișoarei, ca o
unitate să fie aproximativ un metru pe teren. y crește spre sud, ca pe ecran.
"""

from __future__ import annotations

import gzip
import json
import math
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .. import config
from ..export import adresa_scurta
from ..qt import QtCore, QtGui

RADACINA = Path(__file__).resolve().parent.parent.parent
CACHE_OSM = RADACINA / "baza_date" / "cache_osm.json"
CALE_DEM = RADACINA / "ml" / "data" / "dem_timisoara.tif"
PAS_CURBE_M = 1.0         # orașul e aproape plat, deci o curbă la fiecare metru

_LAT0, _LON0 = config.CENTRU_HARTA
_K = 6_378_137 * math.cos(math.radians(_LAT0))


def _merc(lat: float) -> float:
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def in_plan(lat: float, lon: float) -> tuple[float, float]:
    return _K * math.radians(lon - _LON0), -_K * (_merc(lat) - _merc(_LAT0))


def din_plan(x: float, y: float) -> tuple[float, float]:
    """Inversa lui `in_plan`: (lat, lon)."""
    m = _merc(_LAT0) - y / _K
    return math.degrees(2 * math.atan(math.exp(m)) - math.pi / 2), _LON0 + math.degrees(x / _K)


_CLASE = {
    "mare": {"motorway", "trunk", "primary", "secondary",
             "motorway_link", "trunk_link", "primary_link", "secondary_link"},
    "medie": {"tertiary", "tertiary_link"},
    "mica": {"residential", "living_street", "unclassified", "pedestrian", "road"},
    "alee": {"service", "footway", "path", "cycleway", "track"},
    "santier": {"construction"},       # drum închis: îl arătăm întrerupt, altfel strada pare că lipsește
}


@dataclass
class Fundal:
    # clasă -> [(polilinie, dreptunghi)]
    strazi: dict[str, list[tuple[QtGui.QPolygonF, QtCore.QRectF]]] = field(default_factory=dict)
    nume: list[tuple[str, list[tuple[float, float]]]] = field(default_factory=list)   # doar străzile mari
    curbe: list[tuple[QtGui.QPolygonF, QtCore.QRectF, bool]] = field(default_factory=list)  # bool: curbă groasă
    zona: QtCore.QRectF | None = None        # dreptunghiul acoperit de străzi


_fundal: Fundal | None = None
_lacat = threading.Lock()


def fundal() -> Fundal:
    """Se citește o singură dată (~1 s), pe firul care desenează străzile."""
    global _fundal
    with _lacat:
        if _fundal is None:
            f = Fundal({clasa: [] for clasa in _CLASE})
            _citeste_strazi(f)
            try:
                _citeste_curbe(f)
            except Exception as exc:   # fără rasterio sau fără DEM: harta rămâne doar cu străzi
                print(f"[Harta] Fără curbe de nivel ({type(exc).__name__}: {exc})")
            _fundal = f
    return _fundal


def _strazi_oras():
    """(tip, nume, [(lat, lon), ...]) pentru fiecare stradă și zona acoperită."""
    try:
        d = json.loads(gzip.decompress(config.STRAZI.read_bytes()))
        strazi = []
        for tip, nume, coduri in d["strazi"]:
            lat = lon = 0
            puncte = []
            for a, b in zip(coduri[::2], coduri[1::2]):      # diferențe față de punctul dinainte
                lat, lon = lat + a, lon + b
                puncte.append((lat / 1e6, lon / 1e6))
            strazi.append((tip, nume, puncte))
        return strazi, d["zona"]
    except (OSError, ValueError, KeyError) as exc:
        print(f"[Harta] Fără străzile orașului ({type(exc).__name__}: {exc}), folosesc cache-ul modulului 1")
    elemente = json.loads(CACHE_OSM.read_text(encoding="utf-8")).get("elements", [])
    strazi = [(el["tags"].get("highway"), el["tags"].get("name", ""), [(g["lat"], g["lon"]) for g in el["geometry"]])
              for el in elemente if el.get("tags") and el.get("geometry")]
    return strazi, (45.7300, 21.2050, 45.7700, 21.2450)


def zona() -> QtCore.QRectF | None:
    """Zona acoperită de străzi, dacă au fost deja citite (nu blochează firul ferestrei)."""
    return _fundal.zona if _fundal else None


def _citeste_strazi(f: Fundal):
    try:
        strazi, (lat0, lon0, lat1, lon1) = _strazi_oras()
    except (OSError, ValueError) as exc:
        print(f"[Harta] Fără străzi ({type(exc).__name__}: {exc})")
        return
    f.zona = QtCore.QRectF(QtCore.QPointF(*in_plan(lat1, lon0)), QtCore.QPointF(*in_plan(lat0, lon1)))
    clasa_tip = {tip: clasa for clasa, tipuri in _CLASE.items() for tip in tipuri}
    bucati: dict[str, list] = {}
    for tip, nume, linie in strazi:
        clasa = clasa_tip.get(tip)
        if clasa is None or len(linie) < 2:
            continue
        puncte = [in_plan(lat, lon) for lat, lon in linie]
        poligon = QtGui.QPolygonF([QtCore.QPointF(*pt) for pt in puncte])
        f.strazi[clasa].append((poligon, poligon.boundingRect()))
        if clasa in ("mare", "medie", "mica") and nume:
            bucati.setdefault(adresa_scurta(nume), []).append((clasa, puncte))
    ordine = {"mare": 0, "medie": 1, "mica": 2}
    for nume, parti in bucati.items():
        for linie in _leaga([q for _, q in parti]):
            f.nume.append((min(ordine[c] for c, _ in parti), nume, linie))
    f.nume = [(nume, linie) for _, nume, linie in sorted(f.nume, key=lambda n: (n[0], -math.dist(n[2][0], n[2][-1])))]


def _leaga(parti: list[list[tuple[float, float]]]) -> list[list[tuple[float, float]]]:
    """Leagă cap la cap bucățile aceleiași străzi (OSM o taie la fiecare intersecție)."""
    ramase, rezultat = [list(q) for q in parti], []
    while ramase:
        linie = ramase.pop()
        gasit = True
        while gasit:
            gasit = False
            for i, q in enumerate(ramase):
                if q[0] == linie[-1]:
                    linie += q[1:]
                elif q[-1] == linie[0]:
                    linie = q[:-1] + linie
                else:
                    continue
                ramase.pop(i)
                gasit = True
                break
        rezultat.append(linie)
    return rezultat


def _citeste_curbe(f: Fundal):
    """Curbele de nivel dintr-un DEM netezit (altfel s-ar vedea clădirile și zgomotul, nu relieful)."""
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling

    with rasterio.open(CALE_DEM) as r:
        h, w = r.height // 3, r.width // 3
        z = r.read(1, out_shape=(h, w), resampling=Resampling.average).astype(float)
        stanga, jos, dreapta, sus = r.bounds
    fereastra = np.ones(9) / 9
    for _ in range(3):      # trei medii mobile ≈ un filtru gaussian
        for axa in (0, 1):
            z = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 4, mode="edge"), fereastra, "valid"), axa, z)

    def punct(i, j):
        return in_plan(sus - (i + 0.5) * (sus - jos) / h, stanga + (j + 0.5) * (dreapta - stanga) / w)

    for nivel in np.arange(math.ceil(z.min()), z.max(), PAS_CURBE_M):
        for linie in _marching_squares(z, float(nivel)):
            if len(linie) < 14:
                continue
            poligon = QtGui.QPolygonF([QtCore.QPointF(*punct(i, j)) for i, j in linie])
            f.curbe.append((poligon, poligon.boundingRect(), round(nivel) % 5 == 0))


def _marching_squares(z, nivel: float) -> list[list[tuple[float, float]]]:
    """Liniile de altitudine `nivel`, ca liste de puncte (rând, coloană) legate cap la cap."""
    import numpy as np

    peste = z > nivel
    suma = peste[:-1, :-1].astype(int) + peste[:-1, 1:] + peste[1:, :-1] + peste[1:, 1:]
    vecini: dict[tuple, list[tuple]] = {}
    for i, j in zip(*(v.tolist() for v in np.nonzero((suma > 0) & (suma < 4)))):
        taiate = []
        for a, b in (((i, j), (i, j + 1)), ((i, j + 1), (i + 1, j + 1)),
                     ((i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j))):
            if peste[a] != peste[b]:
                taiate.append((a, b))
        for a, b in zip(taiate[::2], taiate[1::2]):
            vecini.setdefault(a, []).append(b)
            vecini.setdefault(b, []).append(a)

    def pozitie(muchie):
        a, b = muchie
        t = float((nivel - z[a]) / (z[b] - z[a]))
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t

    linii, vazute = [], set()
    for start in sorted(vecini, key=lambda m: len(vecini[m])):     # întâi capetele liniilor deschise
        if start in vazute:
            continue
        lant, curent = [start], start
        vazute.add(start)
        while True:
            urmator = next((v for v in vecini[curent] if v not in vazute), None)
            if urmator is None:
                break
            vazute.add(urmator)
            lant.append(urmator)
            curent = urmator
        if len(lant) > 2 and start in vecini[curent]:
            lant.append(start)      # contur închis
        linii.append([pozitie(m) for m in lant])
    return linii
