"""Pregateste DEM-ul pentru aplicatie: decupeaza zona Timisoara si il netezeste.

Intrare: ml/data/dem_timisoara_clip.tif  (sau alta cale data in linia de comanda)
Iesire:  ml/data/dem_timisoara.tif       (fisierul cautat de modulul 2)

Rulare, din radacina proiectului:
    python -m ml.analiza_spatiala.pregateste_dem
"""
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

DATE = Path(__file__).resolve().parent.parent / "data"
CALE_INTRARE = DATE / "dem_timisoara_clip.tif"
CALE_IESIRE = DATE / "dem_timisoara.tif"

# (lon_min, lat_min, lon_max, lat_max): aproximativ tot orasul Timisoara
ZONA = (21.13, 45.69, 21.34, 45.81)


def netezeste(dem: np.ndarray, marime: int = 3) -> np.ndarray:
    """Filtru median: fiecare pixel devine mediana vecinilor (marime x marime)."""
    extins = np.pad(dem, marime // 2, mode="edge")
    ferestre = np.lib.stride_tricks.sliding_window_view(extins, (marime, marime))
    rezultat = np.nanmedian(ferestre, axis=(2, 3)).astype("float32")
    rezultat[np.isnan(dem)] = np.nan  # golurile raman goluri
    return rezultat


def pregateste_dem(cale_intrare=CALE_INTRARE, cale_iesire=CALE_IESIRE) -> None:
    with rasterio.open(cale_intrare) as src:
        if src.crs is None:
            raise ValueError("DEM-ul nu are sistem de coordonate. Exporta-l din nou din ArcGIS Pro.")

        limite = transform_bounds("EPSG:4326", src.crs, *ZONA)
        fereastra = from_bounds(*limite, transform=src.transform)
        fereastra = fereastra.round_offsets().round_lengths()
        try:
            fereastra = fereastra.intersection(Window(0, 0, src.width, src.height))
        except rasterio.errors.WindowError:
            raise ValueError("DEM-ul nu acopera Timisoara. Verifica zona decupata.") from None

        dem = src.read(1, window=fereastra, masked=True).astype("float32").filled(np.nan)
        profil = src.profile.copy()
        transformare = src.window_transform(fereastra)

        vest, sud, est, nord = transform_bounds(
            src.crs, "EPSG:4326", *rasterio.windows.bounds(fereastra, src.transform)
        )

    # Zona strazilor propriu-zise trebuie acoperita complet
    if vest > 21.196 or sud > 45.726 or est < 21.256 or nord < 45.775:
        print("ATENTIE: DEM-ul nu acopera toate strazile. Decupeaza o zona mai mare.")

    dem = netezeste(dem)
    profil.update(
        driver="GTiff", dtype="float32", count=1, nodata=np.nan,
        height=dem.shape[0], width=dem.shape[1], transform=transformare,
        compress="deflate", tiled=False,
    )
    profil.pop("blockxsize", None)
    profil.pop("blockysize", None)

    with rasterio.open(cale_iesire, "w", **profil) as dst:
        dst.write(dem, 1)

    print(f"Am salvat {cale_iesire}")
    print(f"Dimensiune: {dem.shape[1]} x {dem.shape[0]} pixeli")
    print(f"Altitudini: {np.nanmin(dem):.1f} - {np.nanmax(dem):.1f} m")


if __name__ == "__main__":
    pregateste_dem(sys.argv[1] if len(sys.argv) > 1 else CALE_INTRARE)
