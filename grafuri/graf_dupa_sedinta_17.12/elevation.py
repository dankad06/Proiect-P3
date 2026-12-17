"""Elevația nodurilor din raster DEM (Rasterio). Folosit de build_osm_graph(elevation=...)."""
from __future__ import annotations

import numpy as np


def dem_sampler(dem_path: str):
    """Returnează o funcție f(lons, lats) -> elevații (m), citite din DEM (GeoTIFF).

    Funcționează cu DEM în orice CRS; valorile NoData devin NaN (panta = 0 pe acele segmente).
    """
    import rasterio

    src = rasterio.open(dem_path)

    def sample(lons, lats):
        xs, ys = list(map(float, lons)), list(map(float, lats))
        if src.crs is not None and src.crs.to_epsg() != 4326:
            from rasterio.warp import transform
            xs, ys = transform("EPSG:4326", src.crs, xs, ys)
        vals = np.array([v[0] for v in src.sample(zip(xs, ys))], dtype=float)
        if src.nodata is not None:
            vals[vals == src.nodata] = np.nan
        return vals

    return sample
