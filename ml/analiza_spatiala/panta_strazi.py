"""Calculeaza panta fiecarui segment de strada si o salveaza in PostGIS.

Panta (%) = (altitudine_final - altitudine_start) / lungime * 100
Pozitiv = urcare de la nod_start spre nod_end, negativ = coborare.

Rulare, din radacina proiectului (cu PostgreSQL pornit si baza initializata):
    python -m ml.analiza_spatiala.panta_strazi
"""
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform

CALE_DEM = Path(__file__).resolve().parent.parent / "data" / "dem_timisoara.tif"

# DEM-ul are pixeli de ~30 m: pe segmente foarte scurte, o mica eroare de
# altitudine ar da pante uriase. De aceea punem o lungime minima si o limita.
LUNGIME_MINIMA_M = 30.0
PANTA_MAXIMA = 10.0


def capete_din_wkt(wkt: str):
    """'LINESTRING(lon lat,lon lat,...)' -> primul si ultimul punct (lon, lat)."""
    puncte = wkt[wkt.index("(") + 1:wkt.rindex(")")].split(",")
    return tuple(tuple(float(v) for v in p.split()) for p in (puncte[0], puncte[-1]))


def calculeaza_pante(segmente, cale_dem=CALE_DEM):
    """Primeste randurile din obtine_retea_stradala().

    Intoarce (lista de (panta, id_segment), numarul de segmente fara date in DEM).
    """
    capete = [p for rand in segmente for p in capete_din_wkt(rand[6])]
    lons = [p[0] for p in capete]
    lats = [p[1] for p in capete]

    with rasterio.open(cale_dem) as src:
        xs, ys = transform("EPSG:4326", src.crs, lons, lats)
        z = np.array(
            [v.filled(np.nan)[0] for v in src.sample(zip(xs, ys), masked=True)],
            dtype=float,
        )

    rezultate, fara_date = [], 0
    for i, rand in enumerate(segmente):
        id_segment, lungime = rand[0], rand[4]
        diferenta = z[2 * i + 1] - z[2 * i]
        if np.isnan(diferenta):
            fara_date += 1
            panta = 0.0
        else:
            panta = diferenta / max(lungime, LUNGIME_MINIMA_M) * 100.0
            panta = float(np.clip(panta, -PANTA_MAXIMA, PANTA_MAXIMA))
        rezultate.append((round(panta, 2), id_segment))
    return rezultate, fara_date


def main():
    from psycopg2.extras import execute_batch

    from baza_date.conexiune import obtine_conexiune
    from baza_date.interogare import obtine_retea_stradala

    segmente = obtine_retea_stradala()
    if not segmente:
        raise SystemExit("Nu exista segmente. Ruleaza: python -m baza_date.initializare_db")

    rezultate, fara_date = calculeaza_pante(segmente)

    # O singura conexiune pentru toate segmentele (mult mai rapid decat una pe segment)
    conn = obtine_conexiune()
    try:
        with conn, conn.cursor() as cur:
            execute_batch(
                cur,
                "UPDATE retea_stradala SET panta_procent = %s WHERE id = %s",
                rezultate,
                page_size=1000,
            )
    finally:
        conn.close()

    valori = np.abs([p for p, _ in rezultate])
    print(f"Am actualizat {len(rezultate)} segmente ({fara_date} fara date in DEM).")
    print(f"Panta medie: {valori.mean():.2f} %, maxima: {valori.max():.2f} %")


if __name__ == "__main__":
    main()