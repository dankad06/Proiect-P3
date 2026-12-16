import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.mask import mask
from pyproj import Transformer
from shapely.geometry import shape, mapping
from shapely.ops import transform as shapely_transform


def clip_dem_dupa_poligon(
    cale_dem: str | Path,
    cale_poligon_geojson: str | Path,
    cale_iesire_tif: str | Path,
) -> None:
    with open(cale_poligon_geojson, "r", encoding="utf-8") as f:
        gj = json.load(f)

    # Presupunem un FeatureCollection sau Feature cu geometrie Polygon/MultiPolygon în EPSG:4326
    if gj.get("type") == "FeatureCollection":
        geom_4326 = shape(gj["features"][0]["geometry"])
    elif gj.get("type") == "Feature":
        geom_4326 = shape(gj["geometry"])
    else:
        geom_4326 = shape(gj)

    with rasterio.open(cale_dem) as src:
        transformer = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
        geom_in_dem_crs = shapely_transform(transformer.transform, geom_4326)

        out_image, out_transform = mask(
            src,
            [mapping(geom_in_dem_crs)],
            crop=True,
            nodata=np.nan,
        )

        out_meta = src.meta.copy()
        out_meta.update({
            "driver": "GTiff",
            "height": out_image.shape[1],
            "width": out_image.shape[2],
            "transform": out_transform,
            "nodata": np.nan,
            "dtype": "float32",
        })

    Path(cale_iesire_tif).parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(cale_iesire_tif, "w", **out_meta) as dst:
        dst.write(out_image.astype(np.float32))