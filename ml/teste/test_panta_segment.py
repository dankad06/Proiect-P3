from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from pyproj import Transformer

FOLDER_CURENT = Path(__file__).resolve().parent
FISIER_DEM = FOLDER_CURENT / "test_dem.tif"
CRS_METRIC = "EPSG:32634"  # UTM 34N (metri)

with rasterio.open(FISIER_DEM) as src:
    # 1. Reproiectam DEM-ul din grade (4326) in metri (32634)
    transform, width, height = calculate_default_transform(
        src.crs, CRS_METRIC, src.width, src.height, *src.bounds
    )
    dem_metri = np.empty((height, width), dtype=np.float64)

    reproject(
        source=rasterio.band(src, 1),
        destination=dem_metri,
        src_transform=src.transform,
        src_crs=src.crs,
        src_nodata=src.nodata,
        dst_transform=transform,
        dst_crs=CRS_METRIC,
        dst_nodata=np.nan,
        resampling=Resampling.bilinear,
    )

    # Dimensiunea unui pixel in metri pe X si pe Y
    pixel_x = abs(transform.a)
    pixel_y = abs(transform.e)

    # 2. Calculam panta in procente pe fiecare pixel
    # np.gradient intoarce variatia pe randuri (Y) si pe coloane (X)
    dz_dy, dz_dx = np.gradient(dem_metri, pixel_y, pixel_x)
    panta_procent_raster = np.hypot(dz_dx, dz_dy) * 100.0

    # 3. Exemplu de segment de drum (2 puncte in lon, lat -> transformate in 32634)
    lon_min, lat_min, lon_max, lat_max = src.bounds
    pct1_lon_lat = ((lon_min + lon_max) / 2 - 0.003, (lat_min + lat_max) / 2 - 0.002)
    pct2_lon_lat = ((lon_min + lon_max) / 2 + 0.003, (lat_min + lat_max) / 2 + 0.002)

    transformer = Transformer.from_crs(src.crs, CRS_METRIC, always_xy=True)
    x1, y1 = transformer.transform(*pct1_lon_lat)
    x2, y2 = transformer.transform(*pct2_lon_lat)

    # Esantionam 10 puncte de-a lungul segmentului
    xs = np.linspace(x1, x2, 10)
    ys = np.linspace(y1, y2, 10)
    coords = list(zip(xs, ys))

    # Convertim coordonatele (x, y) in indici de pixel (rand, coloana)
    pante_segment = []
    for x, y in coords:
        row, col = rasterio.transform.rowcol(transform, x, y)
        if 0 <= row < height and 0 <= col < width:
            val = panta_procent_raster[row, col]
            if not np.isnan(val):
                pante_segment.append(val)

    print("Numar puncte valide pe segment:", len(pante_segment))
    if pante_segment:
        print("Panta medie segment (%):", round(float(np.mean(pante_segment)), 2))
        print("Panta maxima segment (%):", round(float(np.max(pante_segment)), 2))