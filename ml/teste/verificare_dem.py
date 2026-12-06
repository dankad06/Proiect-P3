from pathlib import Path
import numpy as np
import rasterio

# Folderul in care se afla acest fisier (adica .../ml/teste)
FOLDER_CURENT = Path(__file__).resolve().parent
FISIER_DEM = FOLDER_CURENT / "test_dem.tif"

print("Caut fisierul la:", FISIER_DEM)
print("Exista fisierul?", FISIER_DEM.exists())

with rasterio.open(FISIER_DEM) as src:
    date = src.read(1).astype(float)

    # Daca exista valoare NoData, o transformam in nan ca sa nu strice calculele
    if src.nodata is not None:
        date[date == src.nodata] = np.nan

    print("CRS:", src.crs)
    print("Dimensiuni (randuri, coloane):", src.shape)
    print("Rezolutie pixel:", src.res)
    print("Altitudine minima:", np.nanmin(date))
    print("Altitudine maxima:", np.nanmax(date))