from pathlib import Path
from typing import Any
import numpy as np
import rasterio
from rasterio.warp import Resampling, calculate_default_transform, reproject
from pyproj import Transformer


def incarca_raster_panta(
    cale_dem: str | Path,
    crs_metric: str = "EPSG:32634",
) -> tuple[np.ndarray, Any, str]:
    """
    Incarca un DEM (.tif), il reproiecteaza intr-un sistem metric si calculeaza
    rasterul de panta in procente (%).

    Intoarce:
        panta_raster: matrice 2D cu panta in procente pe fiecare pixel
        transform: transformarea afină a rasterului reproiectat
        crs_sursa: sistemul de coordonate original al DEM-ului
    """
    cale_dem = Path(cale_dem)

    with rasterio.open(cale_dem) as src:
        crs_sursa = str(src.crs)

        transform, width, height = calculate_default_transform(
            src.crs, crs_metric, src.width, src.height, *src.bounds
        )

        dem_metri = np.empty((height, width), dtype=np.float64)

        reproject(
            source=rasterio.band(src, 1),
            destination=dem_metri,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=src.nodata,
            dst_transform=transform,
            dst_crs=crs_metric,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )

    # Dimensiunea unui pixel in metri pe axa X (latime) si pe axa Y (inaltime)
    pixel_x = abs(transform.a)
    pixel_y = abs(transform.e)

    # Gradientul altitudinii: variatia pe randuri (Y) si pe coloane (X)
    dz_dy, dz_dx = np.gradient(dem_metri, pixel_y, pixel_x)

    # Panta in procente: sqrt((dz/dx)^2 + (dz/dy)^2) * 100
    panta_raster = np.hypot(dz_dx, dz_dy) * 100.0

    return panta_raster, transform, crs_sursa


def esantioneaza_linie(
    coordonate_lon_lat: list[tuple[float, float]],
    transformer: Transformer,
    pas_metri: float = 15.0,
) -> list[tuple[float, float]]:
    """
    Transforma o lista de puncte (lon, lat) in coordonate metrice (x, y)
    si adauga puncte intermediare la aproximativ `pas_metri` distanta.
    """
    if len(coordonate_lon_lat) < 2:
        return []

    # Convertim toate punctele liniei in coordonate metrice
    puncte_metrice = [
        transformer.transform(lon, lat) for lon, lat in coordonate_lon_lat
    ]

    puncte_esantionate: list[tuple[float, float]] = []

    for i in range(len(puncte_metrice) - 1):
        x1, y1 = puncte_metrice[i]
        x2, y2 = puncte_metrice[i + 1]

        lungime_subsegment = float(np.hypot(x2 - x1, y2 - y1))
        nr_pasi = max(1, int(lungime_subsegment / pas_metri))

        xs = np.linspace(x1, x2, nr_pasi + 1)
        ys = np.linspace(y1, y2, nr_pasi + 1)

        for x, y in zip(xs, ys):
            puncte_esantionate.append((float(x), float(y)))

    return puncte_esantionate


def calculeaza_panta_segment(
    coordonate_lon_lat: list[tuple[float, float]],
    panta_raster: np.ndarray,
    transform: Any,
    transformer: Transformer,
    pas_metri: float = 15.0,
) -> dict[str, float | int | None]:
    """
    Calculeaza panta medie si maxima (in %) pentru un singur segment de drum.
    """
    puncte_metrice = esantioneaza_linie(
        coordonate_lon_lat=coordonate_lon_lat,
        transformer=transformer,
        pas_metri=pas_metri,
    )

    height, width = panta_raster.shape
    valori_panta: list[float] = []

    for x, y in puncte_metrice:
        row, col = rasterio.transform.rowcol(transform, x, y)
        if 0 <= row < height and 0 <= col < width:
            val = float(panta_raster[row, col])
            if not np.isnan(val):
                valori_panta.append(val)

    if not valori_panta:
        return {
            "panta_medie_procent": None,
            "panta_max_procent": None,
            "puncte_valide": 0,
        }

    return {
        "panta_medie_procent": round(float(np.mean(valori_panta)), 2),
        "panta_max_procent": round(float(np.max(valori_panta)), 2),
        "puncte_valide": len(valori_panta),
    }


def calculeaza_panta_pentru_drumuri(
    cale_dem: str | Path,
    segmente_drum: list[dict[str, Any]],
    crs_metric: str = "EPSG:32634",
    pas_metri: float = 15.0,
) -> list[dict[str, Any]]:
    """
    Calculeaza panta pentru o lista de segmente de drum.

    Fiecare element din `segmente_drum` trebuie sa aiba:
        - "id": identificatorul segmentului
        - "coordonate": lista de tupluri (lon, lat) in EPSG:4326
    """
    panta_raster, transform, crs_sursa = incarca_raster_panta(
        cale_dem=cale_dem,
        crs_metric=crs_metric,
    )
    transformer = Transformer.from_crs(crs_sursa, crs_metric, always_xy=True)

    rezultate: list[dict[str, Any]] = []

    for segment in segmente_drum:
        seg_id = segment["id"]
        coords = segment["coordonate"]

        statistici = calculeaza_panta_segment(
            coordonate_lon_lat=coords,
            panta_raster=panta_raster,
            transform=transform,
            transformer=transformer,
            pas_metri=pas_metri,
        )

        rezultate.append({
            "id": seg_id,
            "nume_strada": segment.get("nume_strada"),
            **statistici,
        })

    return rezultate


if __name__ == "__main__":
    # Exemplu rapid de rulare directa pentru a testa modulul
    baza = Path(__file__).resolve().parent.parent
    dem_test = baza / "teste" / "test_dem.tif"

    with rasterio.open(dem_test) as src:
        lon_min, lat_min, lon_max, lat_max = src.bounds
        centru_lon = (lon_min + lon_max) / 2
        centru_lat = (lat_min + lat_max) / 2

    segmente_exemplu = [
        {
            "id": 1,
            "nume_strada": "Segment test 1",
            "coordonate": [
                (centru_lon - 0.003, centru_lat - 0.002),
                (centru_lon + 0.003, centru_lat + 0.002),
            ],
        },
        {
            "id": 2,
            "nume_strada": "Segment test 2",
            "coordonate": [
                (centru_lon - 0.002, centru_lat + 0.002),
                (centru_lon + 0.002, centru_lat - 0.001),
            ],
        },
    ]

    iesire = calculeaza_panta_pentru_drumuri(
        cale_dem=dem_test,
        segmente_drum=segmente_exemplu,
    )

    for rand in iesire:
        print(rand)