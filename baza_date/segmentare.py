"""Procesare offline (fără bază de date) a datelor OpenStreetMap.

Transformă "way"-urile OSM (străzi întregi) în segmente de graf: fiecare strada
este tăiată la nodurile comune cu alte străzi (intersecții), iar fiecare segment
primește nodul de start, nodul de final și informația de sens unic.
"""
import math
import random
from collections import Counter

# Zona descărcată din OSM: (lat_min, lon_min, lat_max, lon_max)
ZONA_OSM = (45.7300, 21.2050, 45.7700, 21.2450)
# Adresele de test se aleg doar la cel puțin atâta (în grade, ~100 m) de marginea zonei,
# unde rețeaua stradală e completă (la margine străzile se termină brusc)
MARGINE_ADRESE = 0.001

# Drumuri care încă nu există (în lucru / doar planificate)
HIGHWAY_EXCLUSE = {"construction", "proposed", "planned"}

# Tipuri de drum pe care generăm adrese de livrare de test
TIPURI_CU_ADRESE = {
    "residential", "secondary", "primary", "tertiary",
    "living_street", "unclassified",
}


def calculeaza_lungime_m(coords):
    """Lungimea unei linii (lista de (lon, lat)) în metri, formula haversine."""
    lungime = 0.0
    for i in range(len(coords) - 1):
        lon1, lat1 = math.radians(coords[i][0]), math.radians(coords[i][1])
        lon2, lat2 = math.radians(coords[i + 1][0]), math.radians(coords[i + 1][1])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
        lungime += 2 * 6371000 * math.asin(math.sqrt(a))
    return lungime


def drum_existent(tags):
    """False pentru drumurile cu highway = construction / proposed / planned."""
    return tags.get("highway") not in HIGHWAY_EXCLUSE


def filtreaza_ways(elemente):
    """Păstrează doar way-urile cu geometrie validă care există efectiv."""
    rezultat = []
    for el in elemente:
        if el.get("type") != "way":
            continue
        if len(el.get("geometry", [])) < 2:
            continue
        if len(el.get("nodes", [])) != len(el["geometry"]):
            continue
        if not drum_existent(el.get("tags", {})):
            continue
        rezultat.append(el)
    return rezultat


def interpreteaza_sens_unic(tags):
    """Returnează (sens_unic, inversat).

    sens_unic: True dacă drumul se parcurge doar într-un sens.
    inversat:  True pentru oneway=-1 (sensul e invers ordinii nodurilor din OSM).
    Giratoriile (junction=roundabout/circular) sunt implicit cu sens unic.
    """
    oneway = str(tags.get("oneway", "")).strip().lower()
    if oneway in ("-1", "reverse"):
        return True, True
    if oneway in ("yes", "true", "1"):
        return True, False
    if oneway in ("no", "false", "0"):
        return False, False
    if tags.get("junction") in ("roundabout", "circular"):
        return True, False
    return False, False


def taie_in_segmente(ways):
    """Taie fiecare way la nodurile comune (intersecții) și la capete.

    Returnează o listă de dicționare cu cheile:
      osm_id, nume, tip, lungime_m, oneway, nod_start, nod_end, puncte
    Pentru drumurile cu sens unic, `puncte`, `nod_start` și `nod_end` sunt în
    sensul de mers (start -> end), deci graful poate fi orientat direct.
    """
    aparitii = Counter()
    for w in ways:
        aparitii.update(w["nodes"])

    segmente = []
    for w in ways:
        tags = w.get("tags", {})
        noduri = w["nodes"]
        puncte = [(p["lon"], p["lat"]) for p in w["geometry"]]
        sens_unic, inversat = interpreteaza_sens_unic(tags)
        nume = tags.get("name", "Fără nume")
        tip = tags.get("highway", "road")

        # indecșii unde se taie: capete + orice nod care apare de mai multe ori
        taieturi = [
            i for i, n in enumerate(noduri)
            if i == 0 or i == len(noduri) - 1 or aparitii[n] > 1
        ]
        for a, b in zip(taieturi, taieturi[1:]):
            seg_noduri = noduri[a:b + 1]
            seg_puncte = puncte[a:b + 1]
            if inversat:
                seg_noduri = seg_noduri[::-1]
                seg_puncte = seg_puncte[::-1]
            segmente.append({
                "osm_id": w["id"],
                "nume": nume,
                "tip": tip,
                "lungime_m": calculeaza_lungime_m(seg_puncte),
                "oneway": sens_unic,
                "nod_start": seg_noduri[0],
                "nod_end": seg_noduri[-1],
                "puncte": seg_puncte,
            })
    return segmente


def genereaza_adrese_test(ways, numar=45, seed=42):
    """Alege `numar` adrese de test pe străzi reale, cu nume distincte, în interiorul zonei descărcate.

    Punctul adresei este un vârf aflat pe strada respectivă (la mijlocul ei).
    Rezultatul e determinist (același seed -> aceleași adrese).
    Returnează o listă de (adresa_text, lon, lat).
    """
    rng = random.Random(seed)
    lat_min, lon_min, lat_max, lon_max = ZONA_OSM
    pe_nume = {}
    for w in sorted(ways, key=lambda x: x["id"]):
        tags = w.get("tags", {})
        if "name" not in tags or tags.get("highway") not in TIPURI_CU_ADRESE:
            continue
        pct = w["geometry"][len(w["geometry"]) // 2]
        if (lat_min + MARGINE_ADRESE <= pct["lat"] <= lat_max - MARGINE_ADRESE
                and lon_min + MARGINE_ADRESE <= pct["lon"] <= lon_max - MARGINE_ADRESE):
            pe_nume.setdefault(tags["name"], []).append(w)

    nume_alese = rng.sample(sorted(pe_nume), min(numar, len(pe_nume)))
    adrese = []
    for nume in nume_alese:
        w = rng.choice(pe_nume[nume])
        pct = w["geometry"][len(w["geometry"]) // 2]
        adrese.append((f"{nume} nr. {rng.randint(1, 80)}", pct["lon"], pct["lat"]))
    return adrese
