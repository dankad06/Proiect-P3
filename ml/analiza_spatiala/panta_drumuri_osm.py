import json
from pathlib import Path
from analiza_spatiala.panta_drumuri import calculeaza_panta_pentru_drumuri


def incarca_segmente_din_osm(cale_json: str | Path, doar_drumuri: bool = True):
    cale_json = Path(cale_json)
    with open(cale_json, "r", encoding="utf-8") as f:
        date = json.load(f)

    # Tipuri non-auto pe care de obicei vrei să le sari la drumuri
    excluse = {"footway", "pedestrian", "steps", "path", "cycleway"}

    segmente = []
    for el in date.get("elements", []):
        if el.get("type") != "way":
            continue

        geom = el.get("geometry")
        if not geom or len(geom) < 2:
            continue

        tags = el.get("tags", {})
        highway = tags.get("highway")

        if doar_drumuri and (not highway or highway in excluse):
            continue

        # In OSM avem {"lat": ..., "lon": ...}, iar panta_drumuri.py cere (lon, lat)
        coordonate = [(pt["lon"], pt["lat"]) for pt in geom if "lon" in pt and "lat" in pt]
        if len(coordonate) < 2:
            continue

        segmente.append({
            "id": el.get("id"),
            "nume_strada": tags.get("name") or f"way_{el.get('id')}",
            "highway": highway,
            "coordonate": coordonate,
        })

    return segmente


if __name__ == "__main__":
    baza = Path(__file__).resolve().parent.parent
    cale_dem = baza / "teste" / "test_dem.tif"
    cale_json = baza / "data" / "cache_osm.json"

    segmente_osm = incarca_segmente_din_osm(cale_json, doar_drumuri=True)
    print(f"Am extras {len(segmente_osm)} segmente din JSON.")

    rezultate = calculeaza_panta_pentru_drumuri(
        cale_dem=cale_dem,
        segmente_drum=segmente_osm,
        pas_metri=15.0,
    )

    # Filtrăm doar segmentele care chiar cad peste DEM-ul tău
    cu_date = [r for r in rezultate if r["puncte_valide"] > 0]
    print(f"Segmente cu acoperire pe DEM: {len(cu_date)}")

    for r in cu_date[:20]:
        print(r)